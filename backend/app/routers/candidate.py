"""Candidate APIs: assignments, timed session, AI generation, code execution, debugging."""
from http.client import HTTPException
from urllib import request
from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AssessmentSession, User
from ..schemas import CodeRequest, DebugSubmitRequest, GenerateRequest
from ..security import get_current_user, require_candidate
from ..services import assessment_service as svc
from ..services.token_service import summarize
from ..audit import audit

router = APIRouter(prefix="/api", tags=["Candidate assessment"])


@router.get("/candidate/assignments", summary="Challenges assigned to the logged-in candidate")
def my_assignments(user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    sessions = db.scalars(
        select(AssessmentSession).where(AssessmentSession.candidate_id == user.id).order_by(AssessmentSession.id)
    ).all()
    out = []
    for s in sessions:
        svc.refresh_expiry(db, s)
        out.append({
            "session_id": s.id, "status": s.status, "language": s.language,
            "challenge": {"id": s.challenge.id, "title": s.challenge.title, "difficulty": s.challenge.difficulty,
                          "time_limit_minutes": s.challenge.time_limit_minutes,
                          "token_budget": s.challenge.token_budget},
            "assigned_at": s.assigned_at.isoformat() if s.assigned_at else None,
            "score": s.score.total if (s.score and s.status in ("completed", "expired")) else None,
        })
    return out

@router.post("/sessions/{session_id}/retry", status_code = 201)
def retry_assessment(
    session_id: int,
    request: Request,
    user: User = Depends(require_candidate),
    db: Session = Depends(get_db)
):
    old_session = svc.get_owned_session(db, session_id, user)

    svc.refresh_Expiry(db, old_session)

    if old_session.status not in ("completed", "expired"):
        raise HTTPException(
            status_code=409,
            detail="You can retry only after completing or expiring the assessment."
        )

    new_session = AssessmentSession(
        candidate_id=user.id,
        challenge_id=old_session.challenge_id,
        language=old_session.language,
        token_budget=old_session.challenge.token_budget
    )

    db.add(new_session)
    db.flush()

    audit(
        db,
        "session_retired",
        user.id,
        new_session.id,
        {"previous_session_id":old_session.id},
        request
    )

    db.commit()

    return {"session_id": new_session.id}
@router.post("/sessions/{session_id}/start", summary="Start the timed assessment")
def start(session_id: int, request: Request, user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    s = svc.get_owned_session(db, session_id, user)
    svc.start_session(db, s, user, request)
    return svc.candidate_view(s)


@router.get("/sessions/{session_id}", summary="Session state (problem, timer, stage, tokens, last results)")
def get_session(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = svc.get_owned_session(db, session_id, user)
    svc.refresh_expiry(db, s)
    return svc.candidate_view(s)


@router.post("/sessions/{session_id}/ai/generate", summary="Send a prompt to the AI assistant (generate / refine code)")
def generate(session_id: int, body: GenerateRequest, request: Request,
             user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    s = svc.get_owned_session(db, session_id, user)
    return svc.generate_code(db, s, user, body.prompt, body.code, body.include_code, request)


@router.post("/sessions/{session_id}/code", summary="Save a code revision")
def save_code(session_id: int, body: CodeRequest, user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    s = svc.get_owned_session(db, session_id, user)
    return svc.save_code(db, s, user, body.code)


@router.post("/sessions/{session_id}/run", summary="Run code against public + hidden tests in the Docker sandbox")
def run(session_id: int, body: CodeRequest, request: Request,
        user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    s = svc.get_owned_session(db, session_id, user)
    return svc.run_tests(db, s, user, body.code, request)


@router.post("/sessions/{session_id}/debug/submit", summary="Submit the debugging fix + explanation")
def debug_submit(session_id: int, body: DebugSubmitRequest, request: Request,
                 user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    s = svc.get_owned_session(db, session_id, user)
    return svc.submit_debug(db, s, user, body.code, body.explanation, request)


@router.post("/sessions/{session_id}/finish", summary="Finish the assessment and calculate the final score")
def finish(session_id: int, request: Request, user: User = Depends(require_candidate), db: Session = Depends(get_db)):
    s = svc.get_owned_session(db, session_id, user)
    return svc.finish(db, s, user, request)


@router.get("/sessions/{session_id}/history", summary="Prompt history and code revision history")
def history(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = svc.get_owned_session(db, session_id, user)
    return svc.history_view(s)


@router.get("/sessions/{session_id}/tokens", summary="Live token usage dashboard data")
def tokens(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = svc.get_owned_session(db, session_id, user)
    return summarize(s.token_usage, s.token_budget)


@router.get("/sessions/{session_id}/score", summary="Score breakdown (available after completion)")
def score(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = svc.get_owned_session(db, session_id, user)
    svc.refresh_expiry(db, s)
    if s.status not in ("completed", "expired") and user.role != "admin":
        return {"available": False, "message": "The score is shown after you finish the assessment."}
    return {"available": True, "score": s.score.breakdown if s.score else None}
