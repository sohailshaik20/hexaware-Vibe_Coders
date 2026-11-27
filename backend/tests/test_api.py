"""API integration tests: auth, RBAC, the full candidate workflow, admin features and Excel export."""
import io

from openpyxl import load_workbook
from sqlalchemy import select

from app.models import AssessmentSession, User
from app.seed.challenges_data import C1_PY_REF

from .conftest import login

GOOD_PROMPT = ("Read from stdin: first line n, second line n space-separated integers. Print the second largest "
               "unique (distinct) value. Handle the empty list, duplicates, all-equal values and negative numbers. "
               "n up to 10^5, values up to 10^9, efficient. Print NONE if it does not exist.")


def _session_id(client, headers, title_part):
    for a in client.get("/api/candidate/assignments", headers=headers).json():
        if title_part in a["challenge"]["title"]:
            return a["session_id"]
    raise AssertionError("assignment not found")


def test_public_registration_and_login(client, db):
    body = {"full_name": "New Candidate", "email": "new.candidate@example.com", "password": "StrongPass123"}

    created = client.post("/api/auth/register", json=body)
    assert created.status_code == 201, created.text
    assert created.json()["email"] == body["email"]
    assert created.json()["role"] == "candidate"

    stored = db.scalar(select(User).where(User.email == body["email"]))
    assert stored is not None
    assert stored.password_hash != body["password"]
    assert stored.password_hash.startswith("$2")

    duplicate = client.post("/api/auth/register", json=body)
    assert duplicate.status_code == 409

    signed_in = client.post("/api/auth/login", json={"email": body["email"], "password": body["password"]})
    assert signed_in.status_code == 200, signed_in.text
    assert signed_in.json()["user"]["role"] == "candidate"


def test_registration_rejects_short_password(client):
    response = client.post("/api/auth/register", json={
        "full_name": "New Candidate", "email": "short.password@example.com", "password": "short"
    })
    assert response.status_code == 422


def test_login_and_me(client):
    r = client.post("/api/auth/login", json={"email": "admin@promptforge.dev", "password": "wrong"})
    assert r.status_code == 401
    h = login(client, "admin@promptforge.dev", "Forge@Admin1")
    assert client.get("/api/auth/me", headers=h).json()["role"] == "admin"


def test_rbac(client, candidate_headers, admin_headers):
    assert client.get("/api/admin/overview").status_code == 401
    assert client.get("/api/admin/overview", headers=candidate_headers).status_code == 403
    assert client.get("/api/admin/overview", headers=admin_headers).status_code == 200
    # a candidate cannot open another candidate's session
    other = login(client, "priya.raman@promptforge.dev", "Forge@2026")
    sid = _session_id(client, candidate_headers, "Second-Largest")
    assert client.get(f"/api/sessions/{sid}", headers=other).status_code == 403


def test_system_status_reports_mock_mode(client):
    s = client.get("/api/system/status").json()
    assert s["ai"]["mode"] == "mock"
    assert "MOCK" in s["ai"]["label"]


def test_five_synthetic_candidates_have_engine_scores(client, admin_headers):
    rows = [r for r in client.get("/api/admin/sessions", headers=admin_headers).json() if r["is_synthetic"]]
    assert len(rows) == 5
    totals = [r["score"]["total"] for r in rows]
    assert len(set(totals)) == 5  # different outcomes
    for r in rows:
        sc = r["score"]
        assert abs(sc["prompt_quality"] + sc["prompt_improvement"] + sc["test_cases"] + sc["debugging"] - sc["total"]) < 0.01


def test_full_candidate_workflow(client, candidate_headers, admin_headers):
    h = candidate_headers
    sid = _session_id(client, h, "Second-Largest")
    assert client.post(f"/api/sessions/{sid}/ai/generate", headers=h,
                       json={"prompt": GOOD_PROMPT}).status_code == 409  # not started

    v = client.post(f"/api/sessions/{sid}/start", headers=h).json()
    assert v["status"] == "in_progress" and v["seconds_remaining"] > 0
    assert "reference_solution" not in str(v)
    assert all("input" in t for t in v["challenge"]["public_tests"])

    # 1. vague prompt -> mock returns naive code -> tests fail
    r1 = client.post(f"/api/sessions/{sid}/ai/generate", headers=h,
                     json={"prompt": "find the second largest number", "code": "", "include_code": False}).json()
    assert r1["ai_mode"] == "mock" and r1["response_text"].startswith("[MOCK AI]")
    assert r1["usage"]["is_estimated"] is True and r1["usage"]["total_tokens"] > 0
    run1 = client.post(f"/api/sessions/{sid}/run", headers=h, json={"code": r1["generated_code"]}).json()
    assert run1["run"]["passed"] < run1["run"]["total"]
    assert not run1["debugging_activated"]
    for res in run1["run"]["results"]:
        if res["kind"] != "public":
            assert "input" not in res and "expected" not in res and "actual" not in res

    # 2. improved prompt -> reference-quality code
    r2 = client.post(f"/api/sessions/{sid}/ai/generate", headers=h,
                     json={"prompt": GOOD_PROMPT, "code": r1["generated_code"], "include_code": True}).json()
    opt = r2["tokens"]["per_request"][-1]["optimization"]
    assert opt["system_prompt_reused"] and opt["code_included"] and opt["test_feedback_included"]

    # 3. identical request -> cache hit, 0 tokens
    r3 = client.post(f"/api/sessions/{sid}/ai/generate", headers=h,
                     json={"prompt": GOOD_PROMPT, "code": r1["generated_code"], "include_code": True}).json()
    assert r3["cached"] and r3["usage"]["total_tokens"] == 0

    # 4. all tests pass -> bug injected
    run2 = client.post(f"/api/sessions/{sid}/run", headers=h, json={"code": r2["generated_code"]}).json()
    assert run2["run"]["passed"] == run2["run"]["total"]
    assert run2["debugging_activated"]
    buggy = run2["buggy_code"]
    assert buggy != r2["generated_code"]
    assert "operator" not in run2 and "remove_dedup" not in str(run2)

    # AI disabled, earlier code hidden during debugging
    assert client.post(f"/api/sessions/{sid}/ai/generate", headers=h, json={"prompt": "fix it for me please"}).status_code == 409
    hist = client.get(f"/api/sessions/{sid}/history", headers=h).json()
    assert all(r["code"] is None for r in hist["revisions"] if r["stage"] == "coding")

    # 5. submit fix
    d = client.post(f"/api/sessions/{sid}/debug/submit", headers=h, json={
        "code": C1_PY_REF, "explanation": "The set() de-duplication was removed so duplicates were counted twice."}).json()
    assert d["all_debug_tests_passed"]

    # 6. finish -> score
    score = client.post(f"/api/sessions/{sid}/finish", headers=h).json()
    assert score["debugging"]["points"] == 20
    assert score["test_cases"]["points"] == 30
    assert score["total"] > 80
    assert client.get(f"/api/sessions/{sid}/score", headers=h).json()["available"]

    # admin sees bug details
    det = client.get(f"/api/admin/sessions/{sid}", headers=admin_headers).json()
    assert det["bug_injection"]["operator"] == "remove_dedup"
    assert det["bug_injection"]["location_identified"] and det["bug_injection"]["fixed"]
    assert any(a["action"] == "bug_injected" for a in det["audit_log"])


def test_token_budget_blocks_requests(client, candidate_headers, db):
    h = candidate_headers
    sid = _session_id(client, h, "Merge Overlapping")
    client.post(f"/api/sessions/{sid}/start", headers=h)
    s = db.get(AssessmentSession, sid)
    s.tokens_used = s.token_budget  # simulate 100% consumption
    db.commit()
    r = client.post(f"/api/sessions/{sid}/ai/generate", headers=h, json={"prompt": "write the solution please"})
    assert r.status_code == 429
    tok = client.get(f"/api/sessions/{sid}/tokens", headers=h).json()
    assert tok["token_budget"] > 0


def test_admin_challenge_and_candidate_management(client, admin_headers):
    h = admin_headers
    body = {"title": "Sum Two Numbers", "description": "Add two integers.", "input_format": "a b",
            "output_format": "a+b", "supported_languages": ["python"], "time_limit_minutes": 20, "token_budget": 5000,
            "reference_solution": {"python": "a, b = map(int, input().split())\nprint(a + b)\n"},
            "test_cases": [{"kind": "public", "name": "t1", "input_data": "1 2", "expected_output": "3"},
                           {"kind": "hidden", "name": "t2", "input_data": "-1 1", "expected_output": "0"}]}
    c = client.post("/api/admin/challenges", headers=h, json=body).json()
    assert c["test_case_counts"] == {"public": 1, "hidden": 1, "debug": 0}
    t = client.post(f"/api/admin/challenges/{c['id']}/test-cases", headers=h,
                    json={"kind": "debug", "name": "d1", "input_data": "5 5", "expected_output": "10"}).json()
    assert client.put(f"/api/admin/test-cases/{t['id']}", headers=h,
                      json={"kind": "debug", "name": "d1", "input_data": "5 6", "expected_output": "11"}).status_code == 200
    val = client.post(f"/api/admin/challenges/{c['id']}/validate", headers=h).json()
    assert val["python"]["passed"] == 3
    new = client.post("/api/admin/candidates", headers=h,
                      json={"email": "zoe@example.com", "full_name": "Zoe Q", "password": "Password123"}).json()
    a = client.post("/api/admin/assignments", headers=h,
                    json={"candidate_id": new["id"], "challenge_id": c["id"], "language": "python"})
    assert a.status_code == 201
    assert client.delete(f"/api/admin/challenges/{c['id']}", headers=h).status_code == 409  # has a session
    assert client.patch(f"/api/admin/candidates/{new['id']}", headers=h, json={"is_active": False}).json()["is_active"] is False


def test_token_analytics_and_overview(client, admin_headers):
    t = client.get("/api/admin/token-analytics", headers=admin_headers).json()
    assert t["total_tokens"] > 0 and t["per_session"]
    o = client.get("/api/admin/overview", headers=admin_headers).json()
    assert o["candidates"] >= 6 and o["average_score"] is not None


def test_excel_export(client, admin_headers):
    r = client.get("/api/admin/export/excel", headers=admin_headers)
    assert r.status_code == 200
    wb = load_workbook(io.BytesIO(r.content))
    assert wb.sheetnames == ["Candidate Summary", "Score Breakdown", "Token Analytics", "Prompt History", "Test Results"]
    ws = wb["Candidate Summary"]
    assert ws.auto_filter.ref and ws["A1"].value == "Candidate"
    last = ws.max_row
    assert ws.cell(row=last, column=1).value == "TOTAL / AVERAGE"
    assert str(ws.cell(row=last, column=15).value).startswith("=AVERAGE(")


def test_passwords_are_hashed(db):
    u = db.scalar(select(User).where(User.email == "admin@promptforge.dev"))
    assert u.password_hash.startswith("$2") and "Forge@Admin1" not in u.password_hash
