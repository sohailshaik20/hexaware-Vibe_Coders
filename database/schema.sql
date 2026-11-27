-- PostgreSQL schema for the AI-Assisted Coding Challenge Assessment Platform
-- Generated from the Alembic migration (alembic upgrade head --sql). Prefer running Alembic;
-- this file is provided for reference / manual setup:  psql -U assess -d ai_assessment -f database/schema.sql

BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE TABLE users (
    id SERIAL NOT NULL, 
    email VARCHAR(255) NOT NULL, 
    full_name VARCHAR(255) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL, 
    role VARCHAR(20) NOT NULL, 
    is_active BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE INDEX ix_users_role ON users (role);

CREATE TABLE challenges (
    id SERIAL NOT NULL, 
    slug VARCHAR(120) NOT NULL, 
    title VARCHAR(255) NOT NULL, 
    difficulty VARCHAR(20) NOT NULL, 
    description TEXT NOT NULL, 
    input_format TEXT NOT NULL, 
    output_format TEXT NOT NULL, 
    constraints TEXT NOT NULL, 
    examples JSON NOT NULL, 
    supported_languages JSON NOT NULL, 
    time_limit_minutes INTEGER NOT NULL, 
    token_budget INTEGER NOT NULL, 
    rubric JSON NOT NULL, 
    starter_code JSON NOT NULL, 
    reference_solution JSON NOT NULL, 
    mock_naive_solution JSON NOT NULL, 
    bug_config JSON NOT NULL, 
    is_active BOOLEAN NOT NULL, 
    created_by INTEGER, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE UNIQUE INDEX ix_challenges_slug ON challenges (slug);

CREATE TABLE assessment_sessions (
    id SERIAL NOT NULL, 
    candidate_id INTEGER NOT NULL, 
    challenge_id INTEGER NOT NULL, 
    language VARCHAR(20) NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    assigned_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    started_at TIMESTAMP WITH TIME ZONE, 
    deadline_at TIMESTAMP WITH TIME ZONE, 
    debugging_started_at TIMESTAMP WITH TIME ZONE, 
    completed_at TIMESTAMP WITH TIME ZONE, 
    token_budget INTEGER NOT NULL, 
    tokens_used INTEGER NOT NULL, 
    current_code TEXT NOT NULL, 
    conversation_summary TEXT NOT NULL, 
    is_synthetic BOOLEAN NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(candidate_id) REFERENCES users (id) ON DELETE CASCADE, 
    FOREIGN KEY(challenge_id) REFERENCES challenges (id) ON DELETE CASCADE
);

CREATE INDEX ix_assessment_sessions_candidate_id ON assessment_sessions (candidate_id);

CREATE INDEX ix_assessment_sessions_challenge_id ON assessment_sessions (challenge_id);

CREATE INDEX ix_assessment_sessions_status ON assessment_sessions (status);

CREATE TABLE test_cases (
    id SERIAL NOT NULL, 
    challenge_id INTEGER NOT NULL, 
    kind VARCHAR(20) NOT NULL, 
    name VARCHAR(255) NOT NULL, 
    input_data TEXT NOT NULL, 
    expected_output TEXT NOT NULL, 
    order_index INTEGER NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(challenge_id) REFERENCES challenges (id) ON DELETE CASCADE
);

CREATE INDEX ix_test_cases_challenge_id ON test_cases (challenge_id);

CREATE INDEX ix_test_cases_challenge_kind ON test_cases (challenge_id, kind);

CREATE TABLE assessment_audit_logs (
    id SERIAL NOT NULL, 
    user_id INTEGER, 
    session_id INTEGER, 
    action VARCHAR(60) NOT NULL, 
    details JSON NOT NULL, 
    ip_address VARCHAR(64) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(session_id) REFERENCES assessment_sessions (id) ON DELETE CASCADE, 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_assessment_audit_logs_action ON assessment_audit_logs (action);

CREATE INDEX ix_assessment_audit_logs_created_at ON assessment_audit_logs (created_at);

CREATE INDEX ix_assessment_audit_logs_session_id ON assessment_audit_logs (session_id);

CREATE INDEX ix_assessment_audit_logs_user_id ON assessment_audit_logs (user_id);

CREATE TABLE bug_injections (
    id SERIAL NOT NULL, 
    session_id INTEGER NOT NULL, 
    operator VARCHAR(60) NOT NULL, 
    strategy VARCHAR(30) NOT NULL, 
    seed INTEGER NOT NULL, 
    line_number INTEGER NOT NULL, 
    original_snippet TEXT NOT NULL, 
    mutated_snippet TEXT NOT NULL, 
    original_code TEXT NOT NULL, 
    buggy_code TEXT NOT NULL, 
    explanation_keywords JSON NOT NULL, 
    candidate_explanation TEXT NOT NULL, 
    location_identified BOOLEAN NOT NULL, 
    explanation_matched BOOLEAN NOT NULL, 
    fixed BOOLEAN NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(session_id) REFERENCES assessment_sessions (id) ON DELETE CASCADE, 
    UNIQUE (session_id)
);

CREATE TABLE prompt_history (
    id SERIAL NOT NULL, 
    session_id INTEGER NOT NULL, 
    request_number INTEGER NOT NULL, 
    prompt_text TEXT NOT NULL, 
    response_text TEXT NOT NULL, 
    generated_code TEXT NOT NULL, 
    ai_mode VARCHAR(20) NOT NULL, 
    is_cached BOOLEAN NOT NULL, 
    quality JSON NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(session_id) REFERENCES assessment_sessions (id) ON DELETE CASCADE, 
    CONSTRAINT uq_prompt_session_request UNIQUE (session_id, request_number)
);

CREATE INDEX ix_prompt_history_session_id ON prompt_history (session_id);

CREATE TABLE scores (
    id SERIAL NOT NULL, 
    session_id INTEGER NOT NULL, 
    prompt_quality FLOAT NOT NULL, 
    prompt_improvement FLOAT NOT NULL, 
    test_cases FLOAT NOT NULL, 
    debugging FLOAT NOT NULL, 
    total FLOAT NOT NULL, 
    breakdown JSON NOT NULL, 
    calculated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(session_id) REFERENCES assessment_sessions (id) ON DELETE CASCADE, 
    UNIQUE (session_id)
);

CREATE TABLE code_submissions (
    id SERIAL NOT NULL, 
    session_id INTEGER NOT NULL, 
    revision_number INTEGER NOT NULL, 
    code TEXT NOT NULL, 
    language VARCHAR(20) NOT NULL, 
    source VARCHAR(30) NOT NULL, 
    stage VARCHAR(20) NOT NULL, 
    prompt_id INTEGER, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(prompt_id) REFERENCES prompt_history (id) ON DELETE SET NULL, 
    FOREIGN KEY(session_id) REFERENCES assessment_sessions (id) ON DELETE CASCADE, 
    CONSTRAINT uq_submission_session_revision UNIQUE (session_id, revision_number)
);

CREATE INDEX ix_code_submissions_session_id ON code_submissions (session_id);

CREATE TABLE token_usage (
    id SERIAL NOT NULL, 
    session_id INTEGER NOT NULL, 
    candidate_id INTEGER NOT NULL, 
    prompt_id INTEGER, 
    request_number INTEGER NOT NULL, 
    input_tokens INTEGER NOT NULL, 
    output_tokens INTEGER NOT NULL, 
    total_tokens INTEGER NOT NULL, 
    cached_input_tokens INTEGER NOT NULL, 
    is_estimated BOOLEAN NOT NULL, 
    usage_source VARCHAR(30) NOT NULL, 
    model VARCHAR(100) NOT NULL, 
    token_budget INTEGER NOT NULL, 
    cumulative_tokens INTEGER NOT NULL, 
    remaining_tokens INTEGER NOT NULL, 
    optimization JSON NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(candidate_id) REFERENCES users (id) ON DELETE CASCADE, 
    FOREIGN KEY(prompt_id) REFERENCES prompt_history (id) ON DELETE SET NULL, 
    FOREIGN KEY(session_id) REFERENCES assessment_sessions (id) ON DELETE CASCADE
);

CREATE INDEX ix_token_usage_candidate_id ON token_usage (candidate_id);

CREATE INDEX ix_token_usage_session_id ON token_usage (session_id);

CREATE INDEX ix_token_usage_session_request ON token_usage (session_id, request_number);

CREATE TABLE test_execution_results (
    id SERIAL NOT NULL, 
    session_id INTEGER NOT NULL, 
    submission_id INTEGER, 
    run_number INTEGER NOT NULL, 
    stage VARCHAR(20) NOT NULL, 
    total INTEGER NOT NULL, 
    passed INTEGER NOT NULL, 
    public_total INTEGER NOT NULL, 
    public_passed INTEGER NOT NULL, 
    hidden_total INTEGER NOT NULL, 
    hidden_passed INTEGER NOT NULL, 
    debug_total INTEGER NOT NULL, 
    debug_passed INTEGER NOT NULL, 
    results JSON NOT NULL, 
    execution_mode VARCHAR(30) NOT NULL, 
    duration_ms INTEGER NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(session_id) REFERENCES assessment_sessions (id) ON DELETE CASCADE, 
    FOREIGN KEY(submission_id) REFERENCES code_submissions (id) ON DELETE SET NULL
);

CREATE INDEX ix_test_execution_results_session_id ON test_execution_results (session_id);

CREATE INDEX ix_test_execution_results_submission_id ON test_execution_results (submission_id);

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

COMMIT;

