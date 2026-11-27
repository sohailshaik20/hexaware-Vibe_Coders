from app.seed.challenges_data import C1_JS_REF, C1_PY_REF, C2_PY_REF
from app.services.bug_injector import (
    candidate_mutations,
    changed_lines,
    explanation_matches,
    operator_order,
)


def test_python_mutation_is_deterministic():
    a = candidate_mutations("python", C1_PY_REF, ["remove_dedup"], seed=42)
    b = candidate_mutations("python", C1_PY_REF, ["remove_dedup"], seed=42)
    assert [m.buggy_code for m in a] == [m.buggy_code for m in b]
    first = a[0]
    assert first.operator == "remove_dedup"
    assert first.line_number == 5
    assert "sorted(nums, reverse=True)" in first.buggy_code
    # only the mutated segment changes; formatting/comments are preserved
    assert first.buggy_code.replace("sorted(nums", "sorted(set(nums)").replace("reverse=True)", "reverse=True)") \
        .count("\n") == C1_PY_REF.count("\n")


def test_operator_order_rotates_with_seed():
    o1 = operator_order(["remove_dedup"], seed=0)
    o2 = operator_order(["remove_dedup"], seed=1)
    assert o1[0] == o2[0] == "remove_dedup"
    assert o1[1:] != o2[1:]


def test_python_operators_available():
    ops = {m.operator for m in candidate_mutations("python", C1_PY_REF, [], seed=0)}
    assert {"flip_comparison", "off_by_one_index", "remove_dedup", "boundary_constant", "reverse_sort"} <= ops
    ops2 = {m.operator for m in candidate_mutations("python", C2_PY_REF, [], seed=0)}
    assert "off_by_one_index" in ops2


def test_javascript_mutations():
    ms = candidate_mutations("javascript", C1_JS_REF, ["remove_dedup"], seed=3)
    assert ms[0].operator == "remove_dedup"
    assert "[...nums]" in ms[0].buggy_code
    flips = [m for m in ms if m.operator == "flip_comparison"]
    assert flips and all("=>=" not in m.buggy_code for m in flips)  # arrow functions untouched


def test_invalid_python_yields_no_mutations():
    assert candidate_mutations("python", "def (:", [], 0) == []


def test_changed_lines_detects_fixed_line():
    buggy = "a = 1\nb = 2\nc = 3\n"
    fixed = "a = 1\nb = 20\nc = 3\n"
    assert changed_lines(buggy, fixed) == {2}


def test_explanation_matching():
    kw = ["duplicate", "set"]
    assert explanation_matches("The duplicate removal was missing", kw)
    assert not explanation_matches("fixed", kw)
    assert not explanation_matches("I changed some stuff around", kw)
