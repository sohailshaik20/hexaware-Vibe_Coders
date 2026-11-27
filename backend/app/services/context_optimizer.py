"""Builds the smallest useful context for each AI request.

Techniques (each one is recorded per request in token_usage.optimization):
 1. Reused system instructions: one constant system message + a compact problem
    statement form an identical prefix on every request of a session (Azure OpenAI
    automatically caches identical prompt prefixes of 1024+ tokens).
 2. No repeated unchanged context: examples/test data are not resent; previous AI
    code is never resent - only the candidate's CURRENT code, once, and only when the
    candidate opts in ("Include my current code").
 3. Concise conversation summary: older turns are reduced to a one-line rule-based
    summary each (no extra AI call needed to summarise).
 4. Only relevant history: just the most recent exchange is sent verbatim, without
    its code block.
 5. Relevant feedback only: the latest PUBLIC test failures are attached; hidden test
    data is never sent to the model.
 6. Avoid unnecessary requests: identical prompt + identical code is answered from the
    session cache with 0 tokens (handled by the API layer using `cache_key`).
"""
from __future__ import annotations

import hashlib
import re

from .token_service import estimate_messages, estimate_tokens

SYSTEM_INSTRUCTIONS = (
    "You are a coding assistant inside a timed coding assessment. "
    "Write a complete, runnable program that reads from standard input and writes to standard output, "
    "exactly in the format the problem requires. Do not print prompts or extra text. "
    "Respond with a short explanation (max 3 sentences) followed by exactly ONE fenced code block "
    "in the requested language. Do not invent requirements that are not in the problem."
)

RECENT_TURNS = 1
CODE_BLOCK_RE = re.compile(r"```[a-zA-Z0-9_+-]*\n.*?```", re.S)


def compact_problem(challenge) -> str:
    return (
        f"PROBLEM: {challenge.title}\n{challenge.description.strip()}\n"
        f"INPUT: {challenge.input_format.strip()}\n"
        f"OUTPUT: {challenge.output_format.strip()}\n"
        f"CONSTRAINTS: {challenge.constraints.strip()}"
    )


def full_problem_size(challenge) -> int:
    """Size of the naive context: full statement incl. examples."""
    ex = "\n".join(f"{e.get('input','')} -> {e.get('output','')} {e.get('explanation','')}" for e in (challenge.examples or []))
    return estimate_tokens(compact_problem(challenge) + "\n" + ex)


def code_hash(code: str) -> str:
    return hashlib.sha256((code or "").strip().encode()).hexdigest()[:16]


def cache_key(prompt: str, code: str, include_code: bool, language: str) -> str:
    norm = re.sub(r"\s+", " ", prompt.strip().lower())
    return hashlib.sha256(f"{language}|{norm}|{include_code}|{code_hash(code) if include_code else ''}".encode()).hexdigest()


def summary_line(prompt, run_after) -> str:
    text = re.sub(r"\s+", " ", prompt.prompt_text).strip()
    if len(text) > 110:
        text = text[:107] + "..."
    outcome = f"tests {run_after.passed}/{run_after.total} passed" if run_after else "not tested"
    return f"#{prompt.request_number}: \"{text}\" -> {outcome}"


def build_messages(session, challenge, prompt: str, code: str, include_code: bool, language: str):
    """Return (messages, optimization_report). messages = list of (role, content)."""
    previous = [p for p in session.prompts if not p.is_cached]
    runs = list(session.test_runs)

    def run_after(p):
        later = [r for r in runs if r.created_at and p.created_at and r.created_at >= p.created_at]
        return later[0] if later else None

    system = SYSTEM_INSTRUCTIONS + "\n\n" + compact_problem(challenge) + f"\nLANGUAGE: {language}"
    messages: list[tuple[str, str]] = [("system", system)]

    older = previous[:-RECENT_TURNS] if len(previous) > RECENT_TURNS else []
    recent = previous[-RECENT_TURNS:] if previous else []
    summary = ""
    if older:
        summary = "Summary of earlier requests:\n" + "\n".join(summary_line(p, run_after(p)) for p in older)
        messages.append(("system", summary))
    for p in recent:
        messages.append(("user", p.prompt_text))
        explanation = CODE_BLOCK_RE.sub("[code omitted - see current code]", p.response_text or "").strip()
        messages.append(("assistant", explanation[:600] or "[code generated]"))

    # Latest test feedback (public tests only, never hidden data)
    feedback = ""
    if runs:
        last = runs[-1]
        lines = [f"Latest test run: {last.passed}/{last.total} tests passed "
                 f"(public {last.public_passed}/{last.public_total}, hidden {last.hidden_passed}/{last.hidden_total})."]
        for r in (last.results or []):
            if r.get("kind") == "public" and not r.get("passed"):
                lines.append(
                    f"- Public test '{r.get('name')}' failed ({r.get('status')}): input={r.get('input','')[:80]!r} "
                    f"expected={r.get('expected','')[:60]!r} got={r.get('actual','')[:60]!r} {r.get('stderr','')[-160:]}"
                )
        feedback = "\n".join(lines[:5])

    user_parts = [prompt.strip()]
    code_included = bool(include_code and code and code.strip())
    if code_included:
        user_parts.append(f"Current code:\n```{language}\n{code.strip()}\n```")
    if feedback:
        user_parts.append(feedback)
    messages.append(("user", "\n\n".join(user_parts)))

    # What a naive implementation would have sent: full statement + every turn verbatim incl. code
    naive = full_problem_size(challenge) + estimate_tokens(SYSTEM_INSTRUCTIONS)
    for p in previous:
        naive += estimate_tokens(p.prompt_text) + estimate_tokens(p.response_text) + 8
    naive += estimate_tokens(prompt) + estimate_tokens(code or "") + estimate_tokens(feedback) + 8
    sent = estimate_messages(messages)
    report = {
        "system_prompt_reused": len(previous) > 0,
        "history_turns_verbatim": len(recent),
        "history_turns_summarized": len(older),
        "code_included": code_included,
        "code_omitted_reason": None if code_included else ("candidate opted out" if code and code.strip() else "no code yet"),
        "test_feedback_included": bool(feedback),
        "estimated_naive_input_tokens": naive,
        "estimated_input_tokens": sent,
        "estimated_tokens_saved": max(0, naive - sent),
    }
    return messages, report, summary


def extract_code(text: str, language: str) -> str:
    blocks = re.findall(r"```([a-zA-Z0-9_+-]*)\n(.*?)```", text or "", re.S)
    if not blocks:
        return ""
    for lang, body in blocks:
        if lang.lower() in (language, "py" if language == "python" else "js"):
            return body.strip() + "\n"
    return blocks[0][1].strip() + "\n"
