"""Runs code against test cases and builds visibility-aware results.

Hidden and debug tests: candidates only see pass/fail + a generic status
(never the input, expected output, actual output or stderr).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from .executor import ExecutionError, get_executor, validate_code


def normalize_output(text: str) -> str:
    lines = [ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


@dataclass
class TestSpec:
    __test__ = False

    id: int
    kind: str  # public | hidden | debug
    name: str
    input_data: str
    expected_output: str


@dataclass
class EvaluationResult:
    results: list[dict] = field(default_factory=list)
    execution_mode: str = ""
    duration_ms: int = 0

    def count(self, kind: str | None = None, passed: bool | None = None) -> int:
        return sum(
            1
            for r in self.results
            if (kind is None or r["kind"] == kind) and (passed is None or r["passed"] == passed)
        )

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed(self) -> int:
        return self.count(passed=True)

    @property
    def all_passed(self) -> bool:
        return self.total > 0 and self.passed == self.total


def _status(raw, passed: bool) -> str:
    if raw is None:
        return "not_run"
    if raw.timed_out:
        return "time_limit_exceeded"
    if raw.exit_code != 0:
        return "runtime_error"
    return "passed" if passed else "wrong_answer"


def evaluate(language: str, code: str, tests: list[TestSpec]) -> EvaluationResult:
    validate_code(language, code)
    executor = get_executor()
    inputs = {f"{i:03d}": t.input_data for i, t in enumerate(tests)}
    start = time.perf_counter()
    raw_results = executor.run(language, code, inputs) if tests else []
    duration = int((time.perf_counter() - start) * 1000)
    by_key = {r.test_key: r for r in raw_results}
    out = EvaluationResult(execution_mode=executor.mode_name, duration_ms=duration)
    for i, t in enumerate(tests):
        raw = by_key.get(f"{i:03d}")
        actual = normalize_output(raw.stdout) if raw else ""
        passed = bool(raw) and raw.exit_code == 0 and actual == normalize_output(t.expected_output)
        out.results.append(
            {
                "test_case_id": t.id,
                "kind": t.kind,
                "name": t.name,
                "passed": passed,
                "status": _status(raw, passed),
                "time_ms": raw.time_ms if raw else 0,
                # Sensitive fields: stripped by public_view() for hidden/debug tests
                "input": t.input_data,
                "expected": t.expected_output,
                "actual": actual[:2000],
                "stderr": (raw.stderr if raw else "")[-1500:],
            }
        )
    return out


def public_view(results: list[dict]) -> list[dict]:
    """What the candidate is allowed to see."""
    view = []
    hidden_n = debug_n = 0
    for r in results:
        if r["kind"] == "public":
            view.append({k: r[k] for k in ("kind", "name", "passed", "status", "time_ms", "input", "expected", "actual", "stderr")})
        else:
            if r["kind"] == "hidden":
                hidden_n += 1
                label = f"Hidden test #{hidden_n}"
            else:
                debug_n += 1
                label = f"Debug test #{debug_n}"
            view.append({"kind": r["kind"], "name": label, "passed": r["passed"], "status": r["status"], "time_ms": r["time_ms"]})
    return view


__all__ = ["TestSpec", "EvaluationResult", "evaluate", "public_view", "normalize_output", "ExecutionError"]
