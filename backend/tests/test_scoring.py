from types import SimpleNamespace as NS

from app.seed.challenges_data import CHALLENGE_1
from app.services.scoring import calculate_score, score_prompt, similarity

RUBRIC = CHALLENGE_1["rubric"]
GOOD = ("Read from stdin: first line n, second line n space-separated integers. Print the second largest "
        "unique (distinct) value. Handle empty list, duplicates, all equal values, negative numbers. "
        "n up to 10^5, values up to 10^9, efficient O(n log n). Print NONE if it does not exist.")


def test_good_prompt_scores_full_40():
    r = score_prompt(GOOD, RUBRIC)
    assert r["total"] == 40
    assert all(c["points"] == 10 for c in r["criteria"].values())


def test_vague_prompt_scores_low_and_explains_missing():
    r = score_prompt("find the second largest number", RUBRIC)
    assert r["total"] < 15
    assert "duplicates" in r["criteria"]["edge_cases"]["missing"]
    assert "explanation" in r["criteria"]["edge_cases"]


def test_partial_credit_is_proportional():
    r = score_prompt("second largest unique value, handle negative numbers", RUBRIC)
    assert r["criteria"]["problem_understanding"]["points"] == 10
    assert r["criteria"]["edge_cases"]["points"] == 2.5  # 1 of 4 groups


def test_similarity():
    assert similarity("a b c", "a b c") == 1.0
    assert similarity("a b", "c d") == 0.0


def _run(n, passed, total, stage="coding"):
    return NS(run_number=n, passed=passed, total=total, stage=stage, public_passed=min(passed, 3), public_total=3,
              hidden_passed=max(0, passed - 3), hidden_total=total - 3, debug_passed=passed, debug_total=total)


def _session(prompts, runs, bug=None):
    return NS(challenge=NS(rubric=RUBRIC), prompts=prompts, test_runs=runs, bug_injection=bug)


def _prompt(n, text, cached=False):
    return NS(request_number=n, prompt_text=text, is_cached=cached)


def test_perfect_session_scores_100():
    bug = NS(location_identified=True, explanation_matched=True)
    s = _session([_prompt(1, GOOD)], [_run(1, 9, 9), _run(2, 6, 6, "debugging")], bug)
    r = calculate_score(s)
    assert r["total"] == 100
    assert r["formula"] == "40.0 + 10.0 + 30.0 + 20.0 = 100.0"


def test_test_score_proportional_and_no_debug_without_bug():
    s = _session([_prompt(1, "find second largest")], [_run(1, 6, 9)])
    r = calculate_score(s)
    assert r["test_cases"]["points"] == 20.0
    assert r["debugging"]["points"] == 0
    assert r["prompt_improvement"]["effective_refinement"]["points"] == 0  # one prompt, never passed


def test_refinement_rewarded_and_duplicates_penalised():
    prompts = [_prompt(1, "second largest number python"), _prompt(2, "second largest number python please"),
               _prompt(3, GOOD), _prompt(4, GOOD, cached=True)]
    s = _session(prompts, [_run(1, 2, 9), _run(2, 9, 9)])
    r = calculate_score(s)
    pi = r["prompt_improvement"]
    assert pi["effective_refinement"]["points"] == 5
    # 1 near-duplicate (-1) and 1 cached identical request (-0.5)
    assert pi["efficient_refinement"]["points"] == 3.5


def test_debug_partial_credit():
    bug = NS(location_identified=True, explanation_matched=False)
    s = _session([_prompt(1, GOOD)], [_run(1, 9, 9), _run(2, 3, 6, "debugging")], bug)
    d = calculate_score(s)["debugging"]
    assert d["identification"]["points"] == 5
    assert d["fix"]["points"] == 5.0


def test_rubric_keywords_survive_admin_text_editor():
    """The admin rubric editor stores 'label: kw, kw' lines, so keywords must not contain commas,
    colons or surrounding whitespace."""
    from app.seed.challenges_data import CHALLENGES
    for c in CHALLENGES:
        for crit, v in c["rubric"].items():
            if crit == "improvement":
                continue
            for group in v["groups"]:
                for kw in group:
                    assert kw == kw.strip() and "," not in kw and ":" not in kw, (c["slug"], kw)
