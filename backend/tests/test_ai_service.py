"""AI service tests. The Azure path is tested with a stubbed LangChain model (no network)."""
from types import SimpleNamespace as NS

from langchain_core.messages import AIMessage

from app.config import get_settings
from app.seed.challenges_data import CHALLENGE_1
from app.services import ai_service
from app.services.context_optimizer import extract_code

CH = NS(**{k: CHALLENGE_1[k] for k in ("rubric", "reference_solution", "mock_naive_solution", "starter_code")})
MSGS = [("system", "sys"), ("user", "hello")]


def test_mock_mode_is_labelled_and_estimated():
    r = ai_service._mock_generate(MSGS, CH, "second largest", "", "python")
    assert r.mode == "mock" and r.is_estimated and r.usage_source == "mock_estimated"
    assert r.text.startswith("[MOCK AI]")
    assert r.code == CHALLENGE_1["mock_naive_solution"]["python"].strip() + "\n"  # edge cases not mentioned


def test_mock_mode_uses_reference_when_edge_cases_covered():
    r = ai_service._mock_generate(MSGS, CH, "handle empty, duplicates, all equal values and negative numbers", "", "python")
    assert "set(nums)" in r.code


def test_azure_path_records_actual_usage(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "azure_openai_endpoint", "https://example.openai.azure.com/")
    monkeypatch.setattr(s, "azure_openai_api_key", "key")
    monkeypatch.setattr(s, "azure_openai_deployment", "gpt-4o")
    captured = {}

    class FakeLLM:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def invoke(self, messages):
            captured["messages"] = messages
            return AIMessage(
                content="Here you go.\n```python\nprint(1)\n```",
                usage_metadata={"input_tokens": 321, "output_tokens": 45, "total_tokens": 366,
                                "input_token_details": {"cache_read": 128}},
                response_metadata={"model_name": "gpt-4o-2024-08-06"},
            )

    import langchain_openai
    monkeypatch.setattr(langchain_openai, "AzureChatOpenAI", FakeLLM)
    r = ai_service._azure_generate(MSGS, "python", 900)
    assert (r.input_tokens, r.output_tokens, r.cached_input_tokens) == (321, 45, 128)
    assert r.is_estimated is False and r.usage_source == "azure_actual" and r.mode == "azure"
    assert r.code == "print(1)\n"
    assert captured["azure_deployment"] == "gpt-4o" and captured["max_tokens"] == 900
    assert [type(m).__name__ for m in captured["messages"]] == ["SystemMessage", "HumanMessage"]


def test_effective_mode_switches_with_credentials(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "ai_mode", "auto")
    monkeypatch.setattr(s, "azure_openai_api_key", "")
    assert s.effective_ai_mode == "mock"
    monkeypatch.setattr(s, "azure_openai_endpoint", "https://x")
    monkeypatch.setattr(s, "azure_openai_api_key", "k")
    monkeypatch.setattr(s, "azure_openai_deployment", "d")
    assert s.effective_ai_mode == "azure"


def test_extract_code_prefers_requested_language():
    text = "```js\nconsole.log(1)\n```\n```python\nprint(2)\n```"
    assert extract_code(text, "python") == "print(2)\n"
    assert extract_code("no code", "python") == ""
