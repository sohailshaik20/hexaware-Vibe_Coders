from types import SimpleNamespace as NS

import pytest

from app.services.token_service import BudgetError, check_budget, estimate_tokens, summarize, warning_level


def test_estimate_tokens():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("a" * 401) == 101


@pytest.mark.parametrize("used,level", [(0, "ok"), (699, "ok"), (700, "warning"), (899, "warning"),
                                        (900, "high"), (999, "high"), (1000, "exhausted"), (1200, "exhausted")])
def test_warning_thresholds(used, level):
    assert warning_level(used, 1000) == level


def test_budget_blocks_at_100_percent():
    with pytest.raises(BudgetError):
        check_budget(1000, 1000, 10)


def test_budget_blocks_when_request_does_not_fit():
    with pytest.raises(BudgetError):
        check_budget(900, 1000, 80)


def test_budget_returns_output_allowance():
    assert check_budget(100, 1000, 200) == 700


def _rec(n, i, o, src="mock_estimated", est=True):
    return NS(request_number=n, input_tokens=i, output_tokens=o, total_tokens=i + o, cached_input_tokens=0,
              cumulative_tokens=0, remaining_tokens=0, is_estimated=est, usage_source=src,
              optimization={"estimated_tokens_saved": 10}, created_at=None)


def test_summary_counts_actual_and_cache():
    recs = [_rec(1, 300, 100, "azure_actual", False), _rec(2, 0, 0, "cache_hit", False), _rec(3, 400, 200)]
    s = summarize(recs, 1000)
    assert s["tokens_used"] == 1000
    assert s["remaining_tokens"] == 0
    assert s["warning_level"] == "exhausted"
    assert s["ai_calls"] == 2 and s["cache_hits"] == 1
    assert s["any_estimated"] is True
    assert s["estimated_tokens_saved"] == 30
    assert s["suggestions"]
