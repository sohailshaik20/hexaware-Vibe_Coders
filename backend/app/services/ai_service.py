"""AI code generation: Azure OpenAI GPT-4o via LangChain, or a clearly-labelled MOCK.

AI_MODE=auto  -> Azure when AZURE_OPENAI_ENDPOINT / _API_KEY / _DEPLOYMENT are set, else mock
AI_MODE=mock  -> always mock
AI_MODE=azure -> always Azure (errors if not configured)

Mock responses are prefixed with "[MOCK AI]" and their token counts are flagged
as estimates. They are never presented as real Azure OpenAI output.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

from ..config import get_settings
from .context_optimizer import extract_code
from .scoring import score_prompt
from .token_service import estimate_messages, estimate_tokens


class AIServiceError(Exception):
    pass


@dataclass
class AIResult:
    text: str
    code: str
    input_tokens: int
    output_tokens: int
    cached_input_tokens: int
    is_estimated: bool
    usage_source: str
    model: str
    mode: str

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


def current_mode() -> str:
    return get_settings().effective_ai_mode


def ai_status() -> dict:
    s = get_settings()
    mode = s.effective_ai_mode
    return {
        "mode": mode,
        "label": "Azure OpenAI GPT-4o (real)" if mode == "azure" else "MOCK AI (simulated, no Azure credentials)",
        "azure_configured": s.azure_configured,
        "deployment": s.azure_openai_deployment if mode == "azure" else None,
        "token_counts": "actual (from Azure usage metadata)" if mode == "azure" else "estimated (~4 chars/token)",
    }


# ------------------------------------------------------------------ mock

def _mock_generate(messages, challenge, prompt: str, code: str, language: str) -> AIResult:
    """Deterministic simulation. Prompts that miss edge cases get a naive solution,
    so the refine-and-regenerate loop can be demonstrated without Azure."""
    time.sleep(0.4)  # simulate latency
    quality = score_prompt(prompt, challenge.rubric or {})
    edge = quality["criteria"].get("edge_cases", {}).get("points", 0)
    ref = (challenge.reference_solution or {}).get(language, "")
    naive = (challenge.mock_naive_solution or {}).get(language, "")
    wants_fix = any(w in prompt.lower() for w in ("fix", "bug", "error", "failing", "wrong"))
    if (edge >= 5 or (wants_fix and code.strip())) or not naive:
        chosen, note = ref, "The prompt covers the key edge cases, so the solution handles them."
    else:
        chosen, note = naive, (
            "This straightforward version follows the prompt literally. Edge cases were not specified, "
            "so they may not be handled."
        )
    if not chosen:
        chosen = (challenge.starter_code or {}).get(language, "# no solution available\n")
    text = (
        "[MOCK AI] Simulated response - Azure OpenAI is not configured, so no real model was called.\n"
        f"{note}\n\n```{language}\n{chosen.strip()}\n```"
    )
    return AIResult(
        text=text,
        code=chosen.strip() + "\n",
        input_tokens=estimate_messages(messages),
        output_tokens=estimate_tokens(text),
        cached_input_tokens=0,
        is_estimated=True,
        usage_source="mock_estimated",
        model="mock-gpt-4o-simulator",
        mode="mock",
    )


# ------------------------------------------------------------------ azure

def _azure_generate(messages, language: str, max_tokens: int) -> AIResult:
    s = get_settings()
    if not s.azure_configured:
        raise AIServiceError("AI_MODE=azure but Azure OpenAI credentials are not configured in .env")
    try:
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
        from langchain_openai import AzureChatOpenAI
    except ImportError as exc:  # pragma: no cover
        raise AIServiceError(f"LangChain packages missing: {exc}")

    llm = AzureChatOpenAI(
        azure_endpoint=s.azure_openai_endpoint,
        api_key=s.azure_openai_api_key,
        api_version=s.azure_openai_api_version,
        azure_deployment=s.azure_openai_deployment,
        temperature=s.ai_temperature,
        max_tokens=max(64, min(max_tokens, s.ai_max_output_tokens)),
        timeout=60,
        max_retries=1,
    )
    lc_messages = []
    for role, content in messages:
        if role == "system":
            lc_messages.append(SystemMessage(content=content))
        elif role == "assistant":
            lc_messages.append(AIMessage(content=content))
        else:
            lc_messages.append(HumanMessage(content=content))
    try:
        resp = llm.invoke(lc_messages)
    except Exception as exc:  # network / auth / quota errors
        raise AIServiceError(f"Azure OpenAI request failed: {exc}")

    text = resp.content if isinstance(resp.content, str) else str(resp.content)
    usage = getattr(resp, "usage_metadata", None) or {}
    meta = (resp.response_metadata or {}).get("token_usage") or {}
    in_tok = usage.get("input_tokens") or meta.get("prompt_tokens")
    out_tok = usage.get("output_tokens") or meta.get("completion_tokens")
    cached = ((usage.get("input_token_details") or {}).get("cache_read")
              or (meta.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
    estimated = in_tok is None or out_tok is None
    if estimated:  # should not happen with Azure, but never silently pretend
        in_tok = estimate_messages(messages)
        out_tok = estimate_tokens(text)
    return AIResult(
        text=text,
        code=extract_code(text, language),
        input_tokens=int(in_tok),
        output_tokens=int(out_tok),
        cached_input_tokens=int(cached or 0),
        is_estimated=estimated,
        usage_source="azure_estimated" if estimated else "azure_actual",
        model=(resp.response_metadata or {}).get("model_name") or s.azure_openai_deployment,
        mode="azure",
    )


def generate(messages, challenge, prompt: str, code: str, language: str, max_tokens: int) -> AIResult:
    if current_mode() == "azure":
        return _azure_generate(messages, language, max_tokens)
    return _mock_generate(messages, challenge, prompt, code, language)
