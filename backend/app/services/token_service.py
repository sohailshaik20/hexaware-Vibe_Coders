"""Token accounting, budget enforcement, warnings and prompt-efficiency suggestions.

Actual vs estimated usage:
  * Azure mode records the real `usage_metadata` returned by Azure OpenAI
    (is_estimated = False, usage_source = "azure_actual").
  * Mock mode has no model, so tokens are ESTIMATED (~4 characters per token)
    (is_estimated = True, usage_source = "mock_estimated").
  * Pre-request budget checks always use an estimate, because the real count is
    only known after the call.
"""
from __future__ import annotations

import math

WARNING_PCT = 70
HIGH_PCT = 90
CHARS_PER_TOKEN = 4
MESSAGE_OVERHEAD = 4  # per chat message (role/separators), approximates OpenAI chat format


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, math.ceil(len(text) / CHARS_PER_TOKEN))


def estimate_messages(messages: list[tuple[str, str]]) -> int:
    return sum(estimate_tokens(c) + MESSAGE_OVERHEAD for _, c in messages) + 3


def warning_level(used: int, budget: int) -> str:
    if budget <= 0:
        return "exhausted"
    pct = used / budget * 100
    if pct >= 100:
        return "exhausted"
    if pct >= HIGH_PCT:
        return "high"
    if pct >= WARNING_PCT:
        return "warning"
    return "ok"


WARNING_MESSAGES = {
    "ok": "",
    "warning": "You have used over 70% of your token budget. Make each prompt count.",
    "high": "High consumption: over 90% of your token budget is used. Only a few requests remain.",
    "exhausted": "Token budget exhausted. AI requests are disabled; you can still edit and run your code.",
}


class BudgetError(Exception):
    pass


def check_budget(used: int, budget: int, estimated_input: int) -> int:
    """Raise BudgetError if the request must be blocked; return the max output tokens allowed."""
    remaining = budget - used
    if remaining <= 0:
        raise BudgetError(WARNING_MESSAGES["exhausted"])
    if estimated_input + 100 > remaining:
        raise BudgetError(
            f"Not enough tokens left for this request: about {estimated_input} input tokens needed, "
            f"{remaining} remaining. Shorten the prompt or untick 'Include my current code'."
        )
    return remaining - estimated_input


def summarize(records: list, budget: int) -> dict:
    """records: TokenUsage ORM rows (ordered)."""
    used = sum(r.total_tokens for r in records)
    real = [r for r in records if r.usage_source != "cache_hit"]
    per_request = [
        {
            "request_number": r.request_number,
            "input_tokens": r.input_tokens,
            "output_tokens": r.output_tokens,
            "total_tokens": r.total_tokens,
            "cached_input_tokens": r.cached_input_tokens,
            "cumulative_tokens": r.cumulative_tokens,
            "remaining_tokens": r.remaining_tokens,
            "is_estimated": r.is_estimated,
            "usage_source": r.usage_source,
            "optimization": r.optimization or {},
            "timestamp": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]
    level = warning_level(used, budget)
    return {
        "token_budget": budget,
        "tokens_used": used,
        "remaining_tokens": max(0, budget - used),
        "percent_used": round(used / budget * 100, 1) if budget else 100.0,
        "warning_level": level,
        "warning_message": WARNING_MESSAGES[level],
        "requests": len(records),
        "ai_calls": len(real),
        "cache_hits": len(records) - len(real),
        "avg_tokens_per_call": round(sum(r.total_tokens for r in real) / len(real)) if real else 0,
        "estimated_tokens_saved": sum(int((r.optimization or {}).get("estimated_tokens_saved", 0)) for r in records),
        "any_estimated": any(r.is_estimated for r in records),
        "per_request": per_request,
        "suggestions": suggestions(records, prompts_texts=None, budget=budget),
    }


def suggestions(records: list, prompts_texts: list[str] | None, budget: int) -> list[str]:
    tips: list[str] = []
    real = [r for r in records if r.usage_source != "cache_hit"]
    used = sum(r.total_tokens for r in records)
    if not real:
        return [
            "Write one complete prompt: describe the task, the exact input/output format, edge cases and constraints.",
        ]
    avg_in = sum(r.input_tokens for r in real) / len(real)
    avg_out = sum(r.output_tokens for r in real) / len(real)
    code_included = sum(1 for r in real if (r.optimization or {}).get("code_included"))
    if code_included >= 2 and avg_in > 700:
        tips.append("Untick 'Include my current code' when you want a fresh solution - it can save several hundred input tokens per request.")
    if avg_out > 600:
        tips.append("Ask for 'code only, minimal explanation' to reduce output tokens.")
    if len(real) >= 4:
        tips.append("Run the tests before regenerating: the failing test feedback is sent with your next prompt and helps the AI fix the right thing.")
    if any(r.usage_source == "cache_hit" for r in records):
        tips.append("Repeated identical requests were served from cache (0 tokens) - change the prompt if you need a different answer.")
    if budget and used / budget >= WARNING_PCT / 100:
        tips.append("Budget is getting low: edit the code manually for small fixes instead of asking the AI.")
    if not tips:
        tips.append("Good efficiency so far. Keep prompts specific and include edge cases up front.")
    return tips
