"""Administrator APIs: dashboard, challenges, test cases, candidates, results, tokens, export."""
import re
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..audit import audit
from ..config import PROJECT_DIR
from ..database import get_db
from ..models import AssessmentSession, AuditLog, Challenge, Score, TestCase, TokenUsage, User
from ..schemas import AssignmentIn, CandidateIn, CandidateUpdate, ChallengeIn, TestCaseIn
from ..security import hash_password, require_admin
from ..services import assessment_service as svc
from ..services.excel_export import build_workbook
from ..services.executor import LANGUAGES
from ..services.scoring import persist_score, score_prompt
from ..services.test_evaluator import ExecutionError, evaluate
from ..services.token_service import summarize

router = APIRouter(prefix="/api/admin", tags=["Administrator"])


# ------------------------------------------------------------------ serializers

def challenge_out(c: Challenge, full: bool = True) -> dict:
    d = {
        "id": c.id, "slug": c.slug, "title": c.title, "difficulty": c.difficulty,
        "supported_languages": c.supported_languages, "time_limit_minutes": c.time_limit_minutes,
        "token_budget": c.token_budget, "is_active": c.is_active,
        "test_case_counts": {k: sum(1 for t in c.test_cases if t.kind == k) for k in ("public", "hidden", "debug")},
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
    }
    if full:
        d.update({
            "description": c.description, "input_format": c.input_format, "output_format": c.output_format,
            "constraints": c.constraints, "examples": c.examples, "rubric": c.rubric, "starter_code": c.starter_code,
            "reference_solution": c.reference_solution, "mock_naive_solution": c.mock_naive_solution,
            "bug_config": c.bug_config,
            "test_cases": [test_case_out(t) for t in c.test_cases],
        })
    return d


def test_case_out(t: TestCase) -> dict:
    return {"id": t.id, "kind": t.kind, "name": t.name, "input_data": t.input_data,
            "expected_output": t.expected_output, "order_index": t.order_index}


def session_row(s: AssessmentSession) -> dict:
    return {
        "session_id": s.id, "candidate_id": s.candidate_id, "candidate_name": s.candidate.full_name,
        "candidate_email": s.candidate.email, "challenge_id": s.challenge_id, "challenge_title": s.challenge.title,
        "language": s.language, "status": s.status, "is_synthetic": s.is_synthetic,
        "started_at": s.started_at.isoformat() if s.started_at else None,
        "completed_at": s.completed_at.isoformat() if s.completed_at else None,
        "prompts": len(s.prompts), "test_runs": len(s.test_runs),
        "tokens_used": s.tokens_used, "token_budget": s.token_budget,
        "score": None if not s.score else {
            "total": s.score.total, "prompt_quality": s.score.prompt_quality,
            "prompt_improvement": s.score.prompt_improvement, "test_cases": s.score.test_cases,
            "debugging": s.score.debugging,
        },
    }


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:100] or "challenge"


def _validate_languages(langs: list[str]):
    bad = [l for l in langs if l not in LANGUAGES]
    if bad or not langs:
        raise HTTPException(422, f"Supported languages must be a non-empty subset of {list(LANGUAGES)}")


# ------------------------------------------------------------------ dashboard

@router.get("/overview", summary="Dashboard overview statistics")
def overview(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    sessions = db.scalars(select(AssessmentSession)).all()
    by_status: dict[str, int] = {}
    for s in sessions:
        by_status[s.status] = by_status.get(s.status, 0) + 1
    scores = [s.score.total for s in sessions if s.score and s.status in ("completed", "expired")]
    buckets = {"0-39": 0, "40-59": 0, "60-79": 0, "80-100": 0}
    for v in scores:
        k = "0-39" if v < 40 else "40-59" if v < 60 else "60-79" if v < 80 else "80-100"
        buckets[k] += 1
    recent = sorted(sessions, key=lambda s: s.id, reverse=True)[:6]
    return {
        "candidates": db.scalar(select(func.count()).select_from(User).where(User.role == "candidate")),
        "challenges": db.scalar(select(func.count()).select_from(Challenge)),
        "sessions": len(sessions),
        "sessions_by_status": by_status,
        "average_score": round(sum(scores) / len(scores), 1) if scores else None,
        "highest_score": max(scores) if scores else None,
        "total_tokens": sum(s.tokens_used for s in sessions),
        "ai_requests": db.scalar(select(func.count()).select_from(TokenUsage)),
        "score_distribution": [{"range": k, "count": v} for k, v in buckets.items()],
        "recent_sessions": [session_row(s) for s in recent],
    }


# ------------------------------------------------------------------ challenges

@router.get("/challenges", summary="List challenges")
def list_challenges(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [challenge_out(c, full=False) for c in db.scalars(select(Challenge).order_by(Challenge.id)).all()]


@router.get("/challenges/{challenge_id}", summary="Challenge detail incl. hidden tests and reference solution")
def get_challenge(challenge_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    c = db.get(Challenge, challenge_id)
    if not c:
        raise HTTPException(404, "Challenge not found")
    return challenge_out(c)


@router.post("/challenges", status_code=201, summary="Create a challenge (optionally with test cases)")
def create_challenge(body: ChallengeIn, request: Request, admin: User = Depends(require_admin),
                     db: Session = Depends(get_db)):
    _validate_languages(body.supported_languages)
    slug = _slugify(body.slug or body.title)
    if db.scalar(select(Challenge).where(Challenge.slug == slug)):
        slug = f"{slug}-{int(datetime.now().timestamp())}"
    data = body.model_dump(exclude={"test_cases", "slug"})
    c = Challenge(slug=slug, created_by=admin.id, **data)
    for i, t in enumerate(body.test_cases or []):
        c.test_cases.append(TestCase(**{**t.model_dump(), "order_index": t.order_index or i}))
    db.add(c)
    db.flush()
    audit(db, "challenge_created", admin.id, None, {"challenge_id": c.id}, request)
    db.commit()
    return challenge_out(c)


@router.put("/challenges/{challenge_id}", summary="Update a challenge")
def update_challenge(challenge_id: int, body: ChallengeIn, request: Request,
                     admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    c = db.get(Challenge, challenge_id)
    if not c:
        raise HTTPException(404, "Challenge not found")
    _validate_languages(body.supported_languages)
    for k, v in body.model_dump(exclude={"test_cases", "slug"}).items():
        setattr(c, k, v)
    if body.test_cases is not None:
        c.test_cases.clear()
        db.flush()
        for i, t in enumerate(body.test_cases):
            c.test_cases.append(TestCase(**{**t.model_dump(), "order_index": t.order_index or i}))
    audit(db, "challenge_updated", admin.id, None, {"challenge_id": c.id}, request)
    db.commit()
    return challenge_out(c)


@router.delete("/challenges/{challenge_id}", summary="Delete a challenge (only if it has no sessions)")
def delete_challenge(challenge_id: int, request: Request, admin: User = Depends(require_admin),
                     db: Session = Depends(get_db)):
    c = db.get(Challenge, challenge_id)
    if not c:
        raise HTTPException(404, "Challenge not found")
    if db.scalar(select(func.count()).select_from(AssessmentSession).where(AssessmentSession.challenge_id == c.id)):
        raise HTTPException(409, "Challenge has assessment sessions; deactivate it instead of deleting.")
    db.delete(c)
    audit(db, "challenge_deleted", admin.id, None, {"challenge_id": challenge_id}, request)
    db.commit()
    return {"deleted": True}


@router.post("/challenges/{challenge_id}/test-cases", status_code=201, summary="Add a test case")
def add_test_case(challenge_id: int, body: TestCaseIn, admin: User = Depends(require_admin),
                  db: Session = Depends(get_db)):
    c = db.get(Challenge, challenge_id)
    if not c:
        raise HTTPException(404, "Challenge not found")
    t = TestCase(challenge_id=c.id, **body.model_dump())
    if not t.order_index:
        t.order_index = len(c.test_cases)
    db.add(t)
    audit(db, "test_case_created", admin.id, None, {"challenge_id": c.id})
    db.commit()
    return test_case_out(t)


@router.put("/test-cases/{test_case_id}", summary="Update a test case")
def update_test_case(test_case_id: int, body: TestCaseIn, admin: User = Depends(require_admin),
                     db: Session = Depends(get_db)):
    t = db.get(TestCase, test_case_id)
    if not t:
        raise HTTPException(404, "Test case not found")
    for k, v in body.model_dump().items():
        setattr(t, k, v)
    audit(db, "test_case_updated", admin.id, None, {"test_case_id": t.id})
    db.commit()
    return test_case_out(t)


@router.delete("/test-cases/{test_case_id}", summary="Delete a test case")
def delete_test_case(test_case_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    t = db.get(TestCase, test_case_id)
    if not t:
        raise HTTPException(404, "Test case not found")
    db.delete(t)
    audit(db, "test_case_deleted", admin.id, None, {"test_case_id": test_case_id})
    db.commit()
    return {"deleted": True}


@router.post("/challenges/{challenge_id}/validate", summary="Run the reference solution against all test cases")
def validate_challenge(challenge_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    c = db.get(Challenge, challenge_id)
    if not c:
        raise HTTPException(404, "Challenge not found")
    report = {}
    for lang in c.supported_languages:
        code = (c.reference_solution or {}).get(lang)
        if not code:
            report[lang] = {"error": "No reference solution"}
            continue
        try:
            ev = evaluate(lang, code, svc.tests_of(c, "public", "hidden", "debug"))
        except ExecutionError as exc:
            raise HTTPException(503, str(exc))
        report[lang] = {"passed": ev.passed, "total": ev.total, "execution_mode": ev.execution_mode,
                        "failures": [{"name": r["name"], "kind": r["kind"], "status": r["status"],
                                      "expected": r["expected"], "actual": r["actual"], "stderr": r["stderr"]}
                                     for r in ev.results if not r["passed"]]}
    return report


# ------------------------------------------------------------------ candidates

@router.get("/candidates", summary="List candidates with assessment summary")
def list_candidates(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.scalars(select(User).where(User.role == "candidate").order_by(User.id)).all()
    return [{
        "id": u.id, "email": u.email, "full_name": u.full_name, "is_active": u.is_active,
        "created_at": u.created_at.isoformat() if u.created_at else None,
        "sessions": [{"session_id": s.id, "challenge_title": s.challenge.title, "status": s.status,
                      "score": s.score.total if s.score else None} for s in u.sessions],
    } for u in users]


@router.post("/candidates", status_code=201, summary="Create a candidate account")
def create_candidate(body: CandidateIn, request: Request, admin: User = Depends(require_admin),
                     db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "A user with this email already exists")
    u = User(email=email, full_name=body.full_name, password_hash=hash_password(body.password), role="candidate")
    db.add(u)
    db.flush()
    audit(db, "candidate_created", admin.id, None, {"candidate_id": u.id}, request)
    db.commit()
    return {"id": u.id, "email": u.email, "full_name": u.full_name, "is_active": u.is_active, "sessions": []}


@router.patch("/candidates/{candidate_id}", summary="Update / activate / deactivate a candidate")
def update_candidate(candidate_id: int, body: CandidateUpdate, admin: User = Depends(require_admin),
                     db: Session = Depends(get_db)):
    u = db.get(User, candidate_id)
    if not u or u.role != "candidate":
        raise HTTPException(404, "Candidate not found")
    if body.full_name is not None:
        u.full_name = body.full_name
    if body.is_active is not None:
        u.is_active = body.is_active
    if body.password:
        u.password_hash = hash_password(body.password)
    audit(db, "candidate_updated", admin.id, None, {"candidate_id": u.id})
    db.commit()
    return {"id": u.id, "email": u.email, "full_name": u.full_name, "is_active": u.is_active}


@router.post("/assignments", status_code=201, summary="Assign a challenge to a candidate")
def assign(body: AssignmentIn, request: Request, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    u = db.get(User, body.candidate_id)
    c = db.get(Challenge, body.challenge_id)
    if not u or u.role != "candidate":
        raise HTTPException(404, "Candidate not found")
    if not c:
        raise HTTPException(404, "Challenge not found")
    if body.language not in c.supported_languages:
        raise HTTPException(422, f"Language must be one of {c.supported_languages}")
    s = AssessmentSession(candidate_id=u.id, challenge_id=c.id, language=body.language, token_budget=c.token_budget)
    db.add(s)
    db.flush()
    audit(db, "challenge_assigned", admin.id, s.id, {"candidate_id": u.id, "challenge_id": c.id}, request)
    db.commit()
    return {"session_id": s.id}


# ------------------------------------------------------------------ results

@router.get("/sessions", summary="All assessment sessions with scores")
def list_sessions(challenge_id: int | None = None, status: str | None = None,
                  admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    q = select(AssessmentSession).order_by(AssessmentSession.id)
    if challenge_id:
        q = q.where(AssessmentSession.challenge_id == challenge_id)
    if status:
        q = q.where(AssessmentSession.status == status)
    out = []
    for s in db.scalars(q).all():
        svc.refresh_expiry(db, s)
        out.append(session_row(s))
    return out


@router.get("/sessions/{session_id}", summary="Full session report (admin only: includes hidden test details and bug)")
def session_detail(session_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    s = db.get(AssessmentSession, session_id)
    if not s:
        raise HTTPException(404, "Session not found")
    svc.refresh_expiry(db, s)
    rubric = s.challenge.rubric or {}
    bug = s.bug_injection
    return {
        **session_row(s),
        "deadline_at": s.deadline_at.isoformat() if s.deadline_at else None,
        "debugging_started_at": s.debugging_started_at.isoformat() if s.debugging_started_at else None,
        "score_breakdown": s.score.breakdown if s.score else None,
        "prompts": [{
            "request_number": p.request_number, "prompt": p.prompt_text, "response": p.response_text,
            "generated_code": p.generated_code, "ai_mode": p.ai_mode, "cached": p.is_cached,
            "prompt_score": score_prompt(p.prompt_text, rubric),
            "created_at": p.created_at.isoformat() if p.created_at else None,
        } for p in s.prompts],
        "revisions": [{"revision_number": r.revision_number, "source": r.source, "stage": r.stage, "code": r.code,
                       "created_at": r.created_at.isoformat() if r.created_at else None} for r in s.submissions],
        "test_runs": [{**(svc.run_summary(r) or {}), "results": r.results} for r in s.test_runs],
        "tokens": summarize(s.token_usage, s.token_budget),
        "bug_injection": None if not bug else {
            "operator": bug.operator, "strategy": bug.strategy, "seed": bug.seed, "line_number": bug.line_number,
            "original_snippet": bug.original_snippet, "mutated_snippet": bug.mutated_snippet,
            "buggy_code": bug.buggy_code, "candidate_explanation": bug.candidate_explanation,
            "location_identified": bug.location_identified, "explanation_matched": bug.explanation_matched,
            "fixed": bug.fixed,
        },
        "audit_log": [{"action": a.action, "details": a.details, "created_at": a.created_at.isoformat()}
                      for a in db.scalars(select(AuditLog).where(AuditLog.session_id == s.id).order_by(AuditLog.id)).all()],
    }


@router.post("/sessions/{session_id}/recalculate", summary="Recalculate the score with the scoring engine")
def recalculate(session_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    s = db.get(AssessmentSession, session_id)
    if not s:
        raise HTTPException(404, "Session not found")
    if s.status == "assigned":
        raise HTTPException(409, "Session not started")
    score = persist_score(db, s)
    audit(db, "score_recalculated", admin.id, s.id, {"total": score.total})
    db.commit()
    return score.breakdown


@router.get("/token-analytics", summary="Token usage analytics across all candidates")
def token_analytics(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    sessions = db.scalars(select(AssessmentSession).order_by(AssessmentSession.id)).all()
    per_session = []
    timeline = []
    for s in sessions:
        if not s.token_usage:
            continue
        summ = summarize(s.token_usage, s.token_budget)
        per_session.append({
            "session_id": s.id, "candidate_name": s.candidate.full_name, "challenge_title": s.challenge.title,
            "tokens_used": summ["tokens_used"], "token_budget": s.token_budget, "percent_used": summ["percent_used"],
            "ai_calls": summ["ai_calls"], "cache_hits": summ["cache_hits"],
            "avg_tokens_per_call": summ["avg_tokens_per_call"], "warning_level": summ["warning_level"],
            "input_tokens": sum(u.input_tokens for u in s.token_usage),
            "output_tokens": sum(u.output_tokens for u in s.token_usage),
            "estimated_tokens_saved": summ["estimated_tokens_saved"],
            "usage_sources": sorted({u.usage_source for u in s.token_usage}),
            "score": s.score.total if s.score else None,
        })
        for u in s.token_usage:
            timeline.append({"session_id": s.id, "candidate_name": s.candidate.full_name,
                             "request_number": u.request_number, "total_tokens": u.total_tokens,
                             "cumulative_tokens": u.cumulative_tokens, "usage_source": u.usage_source})
    total = sum(p["tokens_used"] for p in per_session)
    calls = sum(p["ai_calls"] for p in per_session)
    return {
        "total_tokens": total,
        "total_input_tokens": sum(p["input_tokens"] for p in per_session),
        "total_output_tokens": sum(p["output_tokens"] for p in per_session),
        "total_ai_calls": calls,
        "total_cache_hits": sum(p["cache_hits"] for p in per_session),
        "avg_tokens_per_call": round(total / calls) if calls else 0,
        "estimated_tokens_saved": sum(p["estimated_tokens_saved"] for p in per_session),
        "per_session": per_session,
        "timeline": timeline,
    }


@router.get("/audit-logs", summary="Assessment audit log")
def audit_logs(limit: int = Query(200, le=1000), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)).all()
    names = {u.id: u.email for u in db.scalars(select(User)).all()}
    return [{"id": a.id, "user": names.get(a.user_id), "session_id": a.session_id, "action": a.action,
             "details": a.details, "ip_address": a.ip_address, "created_at": a.created_at.isoformat()} for a in rows]


@router.get("/export/excel", summary="Download the scorecard workbook (.xlsx)")
def export_excel(request: Request, challenge_id: int | None = None, admin: User = Depends(require_admin),
                 db: Session = Depends(get_db)):
    q = select(AssessmentSession).where(AssessmentSession.status != "assigned").order_by(AssessmentSession.id)
    if challenge_id:
        q = q.where(AssessmentSession.challenge_id == challenge_id)
    sessions = db.scalars(q).all()
    for s in sessions:
        svc.refresh_expiry(db, s)
        if s.score is None:
            persist_score(db, s)
    db.commit()
    data = build_workbook(sessions)
    name = f"scorecards_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    try:  # keep a copy in the project's reports/ folder
        reports = PROJECT_DIR / "reports"
        reports.mkdir(exist_ok=True)
        (reports / name).write_bytes(data)
    except OSError:
        pass
    audit(db, "excel_exported", admin.id, None, {"sessions": len(sessions), "file": name}, request, commit=True)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
