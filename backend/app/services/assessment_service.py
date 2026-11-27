"""Assessment workflow: start -> prompt/generate -> edit -> run tests -> (all pass) inject bug
-> debug -> submit fix -> finish -> score."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..audit import audit
from ..models import (
    AssessmentSession,
    BugInjection,
    CodeSubmission,
    PromptHistory,
    TestExecutionResult,
    TokenUsage,
    User,
    utcnow,
)
from . import ai_service
from .bug_injector import candidate_mutations, changed_lines, explanation_matches
from .context_optimizer import build_messages, cache_key
from .scoring import persist_score, score_prompt
from .test_evaluator import ExecutionError, TestSpec, evaluate, public_view
from .token_service import BudgetError, check_budget, summarize, warning_level

MAX_MUTATION_ATTEMPTS = 8


def _aware(dt):
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# ------------------------------------------------------------------ helpers

def get_owned_session(db: Session, session_id: int, user: User) -> AssessmentSession:
    s = db.get(AssessmentSession, session_id)
    if s is None:
        raise HTTPException(404, "Assessment session not found")
    if user.role != "admin" and s.candidate_id != user.id:
        raise HTTPException(403, "This assessment belongs to another candidate")
    return s


def refresh_expiry(db: Session, s: AssessmentSession) -> None:
    if s.status in ("in_progress", "debugging") and s.deadline_at and utcnow() > _aware(s.deadline_at):
        s.status = "expired"
        s.completed_at = _aware(s.deadline_at)
        persist_score(db, s)
        audit(db, "session_expired", user_id=s.candidate_id, session_id=s.id)
        db.commit()


def require_active(db: Session, s: AssessmentSession, stages: tuple[str, ...] = ("in_progress", "debugging")):
    refresh_expiry(db, s)
    if s.status == "assigned":
        raise HTTPException(409, "Start the assessment first")
    if s.status == "expired":
        raise HTTPException(409, "Time is up - this assessment has expired")
    if s.status == "completed":
        raise HTTPException(409, "This assessment is already completed")
    if s.status not in stages:
        raise HTTPException(409, f"Not allowed in the current stage ({s.status})")


def tests_of(challenge, *kinds: str) -> list[TestSpec]:
    return [
        TestSpec(t.id, t.kind, t.name or f"{t.kind} {t.order_index}", t.input_data, t.expected_output)
        for t in challenge.test_cases
        if t.kind in kinds
    ]


def _next_revision(s: AssessmentSession) -> int:
    return (max((x.revision_number for x in s.submissions), default=0)) + 1


def add_submission(db, s, code, source, stage, prompt_id=None) -> CodeSubmission:
    sub = CodeSubmission(
        session_id=s.id, revision_number=_next_revision(s), code=code, language=s.language,
        source=source, stage=stage, prompt_id=prompt_id,
    )
    db.add(sub)
    s.submissions.append(sub)
    db.flush()
    return sub


def _record_run(db, s, sub, stage, ev) -> TestExecutionResult:
    run = TestExecutionResult(
        session_id=s.id, submission_id=sub.id if sub else None,
        run_number=(max((r.run_number for r in s.test_runs), default=0)) + 1,
        stage=stage, total=ev.total, passed=ev.passed,
        public_total=ev.count("public"), public_passed=ev.count("public", True),
        hidden_total=ev.count("hidden"), hidden_passed=ev.count("hidden", True),
        debug_total=ev.count("debug"), debug_passed=ev.count("debug", True),
        results=ev.results, execution_mode=ev.execution_mode, duration_ms=ev.duration_ms,
    )
    db.add(run)
    s.test_runs.append(run)
    db.flush()
    return run


def run_summary(run: TestExecutionResult | None) -> dict | None:
    if run is None:
        return None
    return {
        "run_number": run.run_number, "stage": run.stage, "passed": run.passed, "total": run.total,
        "public": {"passed": run.public_passed, "total": run.public_total},
        "hidden": {"passed": run.hidden_passed, "total": run.hidden_total},
        "debug": {"passed": run.debug_passed, "total": run.debug_total},
        "execution_mode": run.execution_mode, "duration_ms": run.duration_ms,
        "results": public_view(run.results or []),
        "created_at": run.created_at.isoformat() if run.created_at else None,
    }


# ------------------------------------------------------------------ workflow

def start_session(db, s: AssessmentSession, user, request=None):
    if s.status != "assigned":
        refresh_expiry(db, s)
        return s
    now = utcnow()
    s.status = "in_progress"
    s.started_at = now
    s.deadline_at = now + timedelta(minutes=s.challenge.time_limit_minutes)
    s.token_budget = s.challenge.token_budget
    s.current_code = (s.challenge.starter_code or {}).get(s.language, "")
    audit(db, "session_started", user.id, s.id, {"deadline": s.deadline_at.isoformat()}, request)
    db.commit()
    return s


def generate_code(db, s: AssessmentSession, user, prompt: str, code: str, include_code: bool, request=None) -> dict:
    refresh_expiry(db, s)
    if s.status == "debugging":
        raise HTTPException(409, "The AI assistant is disabled during the debugging stage - "
                                 "this stage measures your own debugging skill.")
    require_active(db, s, ("in_progress",))
    prompt = prompt.strip()
    if len(prompt) < 10:
        raise HTTPException(422, "Prompt is too short - describe what you need (at least 10 characters).")

    challenge = s.challenge
    request_number = len(s.prompts) + 1
    key = cache_key(prompt, code, include_code, s.language)
    cached = next((p for p in s.prompts if not p.is_cached and (p.quality or {}).get("_cache_key") == key), None)

    if cached is not None:
        p = PromptHistory(
            session_id=s.id, request_number=request_number, prompt_text=prompt, response_text=cached.response_text,
            generated_code=cached.generated_code, ai_mode="cache", is_cached=True,
            quality={"total": cached.quality.get("total", 0), "cached_from": cached.request_number},
        )
        db.add(p)
        s.prompts.append(p)
        db.flush()
        usage = TokenUsage(
            session_id=s.id, candidate_id=s.candidate_id, prompt_id=p.id, request_number=request_number,
            input_tokens=0, output_tokens=0, total_tokens=0, is_estimated=False, usage_source="cache_hit",
            model="cache", token_budget=s.token_budget, cumulative_tokens=s.tokens_used,
            remaining_tokens=max(0, s.token_budget - s.tokens_used),
            optimization={"cache_hit": True, "cached_from_request": cached.request_number,
                          "estimated_tokens_saved": next((u.total_tokens for u in s.token_usage if u.prompt_id == cached.id), 0)},
        )
        db.add(usage)
        s.token_usage.append(usage)
        sub = add_submission(db, s, cached.generated_code, "ai_generated", "coding", p.id)
        s.current_code = cached.generated_code
        audit(db, "ai_request_cache_hit", user.id, s.id, {"request_number": request_number}, request)
        db.commit()
        return _generate_response(s, p, usage, sub, cached=True)

    messages, report, summary = build_messages(s, challenge, prompt, code, include_code, s.language)
    try:
        max_out = check_budget(s.tokens_used, s.token_budget, report["estimated_input_tokens"])
    except BudgetError as exc:
        audit(db, "ai_request_blocked_budget", user.id, s.id, {"tokens_used": s.tokens_used}, request, commit=True)
        raise HTTPException(429, str(exc))

    try:
        result = ai_service.generate(messages, challenge, prompt, code, s.language, max_out)
    except ai_service.AIServiceError as exc:
        audit(db, "ai_request_failed", user.id, s.id, {"error": str(exc)[:300]}, request, commit=True)
        raise HTTPException(502, str(exc))

    quality = score_prompt(prompt, challenge.rubric or {})
    quality["_cache_key"] = key  # fingerprint of prompt + code context, used to avoid repeated identical requests
    p = PromptHistory(
        session_id=s.id, request_number=request_number, prompt_text=prompt, response_text=result.text,
        generated_code=result.code, ai_mode=result.mode, is_cached=False, quality=quality,
    )
    db.add(p)
    s.prompts.append(p)
    db.flush()
    s.tokens_used += result.total_tokens
    report["actual_vs_estimated_input"] = {
        "estimated": report["estimated_input_tokens"], "reported": result.input_tokens,
        "reported_is_estimate": result.is_estimated,
    }
    usage = TokenUsage(
        session_id=s.id, candidate_id=s.candidate_id, prompt_id=p.id, request_number=request_number,
        input_tokens=result.input_tokens, output_tokens=result.output_tokens, total_tokens=result.total_tokens,
        cached_input_tokens=result.cached_input_tokens, is_estimated=result.is_estimated,
        usage_source=result.usage_source, model=result.model, token_budget=s.token_budget,
        cumulative_tokens=s.tokens_used, remaining_tokens=max(0, s.token_budget - s.tokens_used),
        optimization=report,
    )
    db.add(usage)
    s.token_usage.append(usage)
    s.conversation_summary = summary
    sub = None
    if result.code:
        sub = add_submission(db, s, result.code, "ai_generated", "coding", p.id)
        s.current_code = result.code
    audit(db, "ai_request", user.id, s.id, {
        "request_number": request_number, "mode": result.mode, "total_tokens": result.total_tokens,
        "estimated": result.is_estimated}, request)
    db.commit()
    return _generate_response(s, p, usage, sub, cached=False)


def _generate_response(s, p, usage, sub, cached: bool) -> dict:
    return {
        "request_number": p.request_number,
        "response_text": p.response_text,
        "generated_code": p.generated_code,
        "ai_mode": p.ai_mode,
        "cached": cached,
        "revision_number": sub.revision_number if sub else None,
        "usage": {
            "input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens,
            "total_tokens": usage.total_tokens, "is_estimated": usage.is_estimated,
            "usage_source": usage.usage_source,
        },
        "tokens": summarize(s.token_usage, s.token_budget),
    }


def save_code(db, s, user, code: str):
    require_active(db, s)
    stage = "debugging" if s.status == "debugging" else "coding"
    last = s.submissions[-1].code if s.submissions else None
    s.current_code = code
    sub = None
    if code != last:
        sub = add_submission(db, s, code, "candidate_edit", stage)
    db.commit()
    return {"saved": True, "revision_number": sub.revision_number if sub else None}


def run_tests(db, s: AssessmentSession, user, code: str, request=None) -> dict:
    require_active(db, s)
    s.current_code = code
    if s.status == "debugging":
        # practice run during debugging: public tests only, not scored
        try:
            ev = evaluate(s.language, code, tests_of(s.challenge, "public"))
        except ExecutionError as exc:
            raise HTTPException(503, str(exc))
        db.commit()
        return {"stage": "debugging", "practice": True, "run": {
            "passed": ev.passed, "total": ev.total, "execution_mode": ev.execution_mode,
            "results": public_view(ev.results), "public": {"passed": ev.passed, "total": ev.total},
            "hidden": {"passed": 0, "total": 0}, "debug": {"passed": 0, "total": 0}}, "debugging_activated": False}

    try:
        ev = evaluate(s.language, code, tests_of(s.challenge, "public", "hidden"))
    except ExecutionError as exc:
        raise HTTPException(503, str(exc))
    sub = add_submission(db, s, code, "test_run", "coding")
    run = _record_run(db, s, sub, "coding", ev)
    audit(db, "tests_run", user.id, s.id, {"run": run.run_number, "passed": run.passed, "total": run.total}, request)
    response = {"stage": "coding", "practice": False, "run": run_summary(run), "debugging_activated": False}
    if ev.all_passed:
        bug = inject_bug(db, s, code)
        response.update({
            "debugging_activated": True,
            "buggy_code": bug.buggy_code,
            "message": "All tests passed! Debugging stage activated: a bug has been injected into your code. "
                       "Find it, fix it, explain it, and submit the fix."
                       + (" (Your code could not be mutated safely, so the reference solution with a bug was loaded.)"
                          if bug.strategy == "reference_fallback" else ""),
        })
    db.commit()
    return response


def inject_bug(db, s: AssessmentSession, code: str) -> BugInjection:
    if s.bug_injection is not None:
        return s.bug_injection
    challenge = s.challenge
    cfg = challenge.bug_config or {}
    debug_tests = tests_of(challenge, "debug")
    chosen = None
    for m in candidate_mutations(s.language, code, cfg.get("preferred_operators", []), seed=s.id)[:MAX_MUTATION_ATTEMPTS]:
        try:
            ev = evaluate(s.language, m.buggy_code, debug_tests)
        except ExecutionError:
            continue
        fails = [r for r in ev.results if not r["passed"]]
        if fails and not all(r["status"] == "runtime_error" for r in fails):
            chosen = m
            break
    if chosen is not None:
        bug = BugInjection(
            session_id=s.id, operator=chosen.operator, strategy="mutation", seed=s.id,
            line_number=chosen.line_number, original_snippet=chosen.original_snippet,
            mutated_snippet=chosen.mutated_snippet, original_code=code, buggy_code=chosen.buggy_code,
            explanation_keywords=chosen.keywords,
        )
    else:
        fb = (cfg.get("fallback") or {}).get(s.language) or {}
        ref = (challenge.reference_solution or {}).get(s.language, code)
        bug = BugInjection(
            session_id=s.id, operator=fb.get("operator", "reference_bug"), strategy="reference_fallback", seed=s.id,
            line_number=int(fb.get("line_number", 1)), original_snippet=fb.get("original_snippet", ""),
            mutated_snippet=fb.get("mutated_snippet", ""), original_code=ref,
            buggy_code=fb.get("buggy_code", ref), explanation_keywords=fb.get("keywords", []),
        )
    db.add(bug)
    s.bug_injection = bug
    s.status = "debugging"
    s.debugging_started_at = utcnow()
    s.current_code = bug.buggy_code
    add_submission(db, s, bug.buggy_code, "bug_injected", "debugging")
    audit(db, "bug_injected", s.candidate_id, s.id, {"strategy": bug.strategy})  # details stay server-side
    return bug


def submit_debug(db, s: AssessmentSession, user, code: str, explanation: str, request=None) -> dict:
    require_active(db, s, ("debugging",))
    bug = s.bug_injection
    try:
        ev = evaluate(s.language, code, tests_of(s.challenge, "debug"))
    except ExecutionError as exc:
        raise HTTPException(503, str(exc))
    sub = add_submission(db, s, code, "debug_submission", "debugging")
    run = _record_run(db, s, sub, "debugging", ev)
    bug.candidate_explanation = explanation
    bug.location_identified = bug.line_number in changed_lines(bug.buggy_code, code)
    bug.explanation_matched = explanation_matches(explanation, bug.explanation_keywords or [])
    bug.fixed = ev.all_passed
    s.current_code = code
    audit(db, "debug_submitted", user.id, s.id, {"run": run.run_number, "passed": run.passed, "total": run.total}, request)
    db.commit()
    return {
        "run": run_summary(run),
        "all_debug_tests_passed": ev.all_passed,
        "message": "All debugging tests pass. You can finish the assessment." if ev.all_passed
        else "Some debugging tests still fail. Keep investigating, or finish the assessment.",
    }


def finish(db, s: AssessmentSession, user, request=None) -> dict:
    refresh_expiry(db, s)
    if s.status in ("in_progress", "debugging"):
        s.status = "completed"
        s.completed_at = utcnow()
        audit(db, "session_completed", user.id, s.id, {}, request)
    if s.status == "assigned":
        raise HTTPException(409, "Assessment has not been started")
    score = persist_score(db, s)
    db.commit()
    return score.breakdown


# ------------------------------------------------------------------ views

def candidate_view(s: AssessmentSession) -> dict:
    c = s.challenge
    debugging = s.status == "debugging"
    last_run = next((r for r in reversed(s.test_runs)), None)
    now = utcnow()
    remaining = None
    if s.deadline_at and s.status in ("in_progress", "debugging"):
        remaining = max(0, int((_aware(s.deadline_at) - now).total_seconds()))
    return {
        "id": s.id,
        "status": s.status,
        "stage": {"assigned": "not_started", "in_progress": "coding", "debugging": "debugging"}.get(s.status, "finished"),
        "language": s.language,
        "started_at": s.started_at.isoformat() if s.started_at else None,
        "deadline_at": _aware(s.deadline_at).isoformat() if s.deadline_at else None,
        "seconds_remaining": remaining,
        "current_code": s.current_code,
        "challenge": {
            "id": c.id, "title": c.title, "difficulty": c.difficulty, "description": c.description,
            "input_format": c.input_format, "output_format": c.output_format, "constraints": c.constraints,
            "examples": c.examples, "time_limit_minutes": c.time_limit_minutes,
            "public_tests": [{"name": t.name, "input": t.input_data, "expected": t.expected_output}
                             for t in c.test_cases if t.kind == "public"],
            "hidden_test_count": sum(1 for t in c.test_cases if t.kind == "hidden"),
            "debug_test_count": sum(1 for t in c.test_cases if t.kind == "debug"),
        },
        "debugging": {
            "active": debugging,
            "injected": s.bug_injection is not None,
            "submitted": any(r.stage == "debugging" for r in s.test_runs),
        },
        "last_run": run_summary(last_run),
        "tokens": summarize(s.token_usage, s.token_budget),
        "ai": ai_service.ai_status(),
        "ai_enabled": s.status == "in_progress" and warning_level(s.tokens_used, s.token_budget) != "exhausted",
        "score": s.score.breakdown if (s.score and s.status in ("completed", "expired")) else None,
    }


def history_view(s: AssessmentSession) -> dict:
    debugging = s.status == "debugging"
    hide = "Hidden during the debugging stage"
    return {
        "prompts": [
            {
                "request_number": p.request_number, "prompt": p.prompt_text,
                "response": p.response_text if not debugging else hide,
                "generated_code": p.generated_code if not debugging else None,
                "ai_mode": p.ai_mode, "cached": p.is_cached,
                "prompt_score": (p.quality or {}).get("total"),
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in s.prompts
        ],
        "revisions": [
            {
                "revision_number": r.revision_number, "source": r.source, "stage": r.stage,
                "code": r.code if (not debugging or r.stage == "debugging") else None,
                "lines": len(r.code.splitlines()),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in s.submissions
        ],
        "code_hidden_reason": hide if debugging else None,
    }
