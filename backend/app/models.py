"""SQLAlchemy ORM models (PostgreSQL schema).

The Alembic migration in alembic/versions/0001_initial_schema.py creates exactly these tables.
"""
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # admin | candidate
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    sessions: Mapped[list["AssessmentSession"]] = relationship(
        back_populates="candidate", foreign_keys="AssessmentSession.candidate_id"
    )


class Challenge(Base):
    __tablename__ = "challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="easy", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    input_format: Mapped[str] = mapped_column(Text, nullable=False, default="")
    output_format: Mapped[str] = mapped_column(Text, nullable=False, default="")
    constraints: Mapped[str] = mapped_column(Text, nullable=False, default="")
    examples: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    supported_languages: Mapped[list] = mapped_column(JSON, nullable=False, default=lambda: ["python"])
    time_limit_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    token_budget: Mapped[int] = mapped_column(Integer, nullable=False, default=20000)
    rubric: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    starter_code: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    # HIDDEN from candidates:
    reference_solution: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    mock_naive_solution: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    bug_config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    test_cases: Mapped[list["TestCase"]] = relationship(
        back_populates="challenge", cascade="all, delete-orphan", order_by="TestCase.order_index"
    )


class TestCase(Base):
    __tablename__ = "test_cases"
    __test__ = False  # tell pytest this is not a test class

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    challenge_id: Mapped[int] = mapped_column(
        ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # public | hidden | debug
    name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    input_data: Mapped[str] = mapped_column(Text, nullable=False, default="")
    expected_output: Mapped[str] = mapped_column(Text, nullable=False, default="")
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    challenge: Mapped[Challenge] = relationship(back_populates="test_cases")

    __table_args__ = (Index("ix_test_cases_challenge_kind", "challenge_id", "kind"),)


class AssessmentSession(Base):
    __tablename__ = "assessment_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    challenge_id: Mapped[int] = mapped_column(
        ForeignKey("challenges.id", ondelete="CASCADE"), nullable=False, index=True
    )
    language: Mapped[str] = mapped_column(String(20), nullable=False, default="python")
    # assigned | in_progress | debugging | completed | expired
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="assigned", index=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    debugging_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    token_budget: Mapped[int] = mapped_column(Integer, nullable=False, default=20000)
    tokens_used: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    current_code: Mapped[str] = mapped_column(Text, nullable=False, default="")
    conversation_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    candidate: Mapped[User] = relationship(back_populates="sessions", foreign_keys=[candidate_id])
    challenge: Mapped[Challenge] = relationship()
    prompts: Mapped[list["PromptHistory"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="PromptHistory.request_number"
    )
    submissions: Mapped[list["CodeSubmission"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="CodeSubmission.revision_number"
    )
    test_runs: Mapped[list["TestExecutionResult"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="TestExecutionResult.run_number"
    )
    token_usage: Mapped[list["TokenUsage"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="TokenUsage.request_number"
    )
    bug_injection: Mapped["BugInjection | None"] = relationship(
        back_populates="session", cascade="all, delete-orphan", uselist=False
    )
    score: Mapped["Score | None"] = relationship(back_populates="session", cascade="all, delete-orphan", uselist=False)


class PromptHistory(Base):
    __tablename__ = "prompt_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_number: Mapped[int] = mapped_column(Integer, nullable=False)
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    response_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    generated_code: Mapped[str] = mapped_column(Text, nullable=False, default="")
    ai_mode: Mapped[str] = mapped_column(String(20), nullable=False)  # mock | azure | cache
    is_cached: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    quality: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped[AssessmentSession] = relationship(back_populates="prompts")

    __table_args__ = (UniqueConstraint("session_id", "request_number", name="uq_prompt_session_request"),)


class CodeSubmission(Base):
    __tablename__ = "code_submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(20), nullable=False)
    # ai_generated | candidate_edit | test_run | bug_injected | debug_submission
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    stage: Mapped[str] = mapped_column(String(20), nullable=False, default="coding")  # coding | debugging
    prompt_id: Mapped[int | None] = mapped_column(
        ForeignKey("prompt_history.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped[AssessmentSession] = relationship(back_populates="submissions")

    __table_args__ = (UniqueConstraint("session_id", "revision_number", name="uq_submission_session_revision"),)


class TestExecutionResult(Base):
    __tablename__ = "test_execution_results"
    __test__ = False

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    submission_id: Mapped[int | None] = mapped_column(
        ForeignKey("code_submissions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    run_number: Mapped[int] = mapped_column(Integer, nullable=False)
    stage: Mapped[str] = mapped_column(String(20), nullable=False)  # coding | debugging
    total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    passed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    public_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    public_passed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hidden_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hidden_passed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    debug_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    debug_passed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    results: Mapped[list] = mapped_column(JSON, nullable=False, default=list)  # full detail (admin only)
    execution_mode: Mapped[str] = mapped_column(String(30), nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped[AssessmentSession] = relationship(back_populates="test_runs")


class TokenUsage(Base):
    __tablename__ = "token_usage"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    candidate_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    prompt_id: Mapped[int | None] = mapped_column(
        ForeignKey("prompt_history.id", ondelete="SET NULL"), nullable=True
    )
    request_number: Mapped[int] = mapped_column(Integer, nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cached_input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_estimated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # azure_actual | mock_estimated | cache_hit | seed_synthetic
    usage_source: Mapped[str] = mapped_column(String(30), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    token_budget: Mapped[int] = mapped_column(Integer, nullable=False)
    cumulative_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    remaining_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    optimization: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped[AssessmentSession] = relationship(back_populates="token_usage")

    __table_args__ = (Index("ix_token_usage_session_request", "session_id", "request_number"),)


class BugInjection(Base):
    __tablename__ = "bug_injections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    operator: Mapped[str] = mapped_column(String(60), nullable=False)
    strategy: Mapped[str] = mapped_column(String(30), nullable=False)  # mutation | reference_fallback
    seed: Mapped[int] = mapped_column(Integer, nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    original_snippet: Mapped[str] = mapped_column(Text, nullable=False)
    mutated_snippet: Mapped[str] = mapped_column(Text, nullable=False)
    original_code: Mapped[str] = mapped_column(Text, nullable=False)
    buggy_code: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_keywords: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    candidate_explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    location_identified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    explanation_matched: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fixed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped[AssessmentSession] = relationship(back_populates="bug_injection")


class Score(Base):
    __tablename__ = "scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    prompt_quality: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    prompt_improvement: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    test_cases: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    debugging: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    total: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    breakdown: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped[AssessmentSession] = relationship(back_populates="score")


class AuditLog(Base):
    __tablename__ = "assessment_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    session_id: Mapped[int | None] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    details: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    ip_address: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
