"""Explainable, rule-based scoring engine (100 points). No subjective AI judgement.

Prompt Quality ........ 40  (4 criteria x 10, keyword-group coverage of the BEST prompt)
Prompt Improvement .... 10  (effective refinement 5 + efficient refinement 5)
Test Cases ............ 30  (30 x passed / total on the qualifying run)
Debugging ............. 20  (bug identification 10 + debug tests 10)

Every number is accompanied by a human-readable explanation of how it was computed.
"""
from __future__ import annotations

import re

CRITERIA = [
    ("problem_understanding", "Problem understanding"),
    ("io_requirements", "Input/output requirements"),
    ("edge_cases", "Edge case coverage"),
    ("constraints", "Constraints and expected behaviour"),
]

DEFAULT_IMPROVEMENT = {"similarity_threshold": 0.75, "max_efficient_prompts": 4}


def _round_half(x: float) -> float:
    return round(x * 2) / 2


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def score_prompt(prompt: str, rubric: dict) -> dict:
    """Score a single prompt against the rubric's keyword groups (max 40)."""
    text = _norm(prompt)
    criteria = {}
    total = 0.0
    for key, label in CRITERIA:
        groups = (rubric.get(key) or {}).get("groups", [])
        names = (rubric.get(key) or {}).get("labels", [])
        matched, missing = [], []
        for i, group in enumerate(groups):
            name = names[i] if i < len(names) else " / ".join(group[:2])
            if any(_norm(k) in text for k in group):
                matched.append(name)
            else:
                missing.append(name)
        pts = _round_half(10 * len(matched) / len(groups)) if groups else 0.0
        total += pts
        criteria[key] = {
            "label": label,
            "points": pts,
            "max": 10,
            "matched": matched,
            "missing": missing,
            "explanation": f"{len(matched)}/{len(groups)} required aspects mentioned -> 10 x {len(matched)}/{len(groups)} = {pts}",
        }
    return {"total": total, "max": 40, "criteria": criteria}


def similarity(a: str, b: str) -> float:
    ta, tb = set(_norm(a).split()), set(_norm(b).split())
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def _pass_rate(run) -> float:
    return run.passed / run.total if run and run.total else 0.0


def calculate_score(session) -> dict:
    """session: AssessmentSession ORM object with prompts, test_runs, bug_injection loaded."""
    challenge = session.challenge
    rubric = challenge.rubric or {}
    imp_cfg = {**DEFAULT_IMPROVEMENT, **(rubric.get("improvement") or {})}
    prompts = [p for p in session.prompts if not p.is_cached]
    all_prompts = list(session.prompts)
    coding_runs = [r for r in session.test_runs if r.stage == "coding"]
    debug_runs = [r for r in session.test_runs if r.stage == "debugging"]

    # ---------------- Prompt quality (40)
    scored = [(p, score_prompt(p.prompt_text, rubric)) for p in prompts]
    if scored:
        best_prompt, best = max(scored, key=lambda x: (x[1]["total"], -x[0].request_number))
        pq_points = best["total"]
        pq = {
            "points": pq_points,
            "max": 40,
            "best_prompt_request_number": best_prompt.request_number,
            "best_prompt_excerpt": best_prompt.prompt_text[:300],
            "criteria": best["criteria"],
            "explanation": f"Best of {len(prompts)} prompt(s) is request #{best_prompt.request_number}; sum of 4 criteria = {pq_points}/40.",
            "per_prompt": [{"request_number": p.request_number, "score": s["total"]} for p, s in scored],
        }
    else:
        pq_points = 0.0
        pq = {"points": 0.0, "max": 40, "criteria": {}, "explanation": "No AI prompts were submitted.", "per_prompt": []}

    # ---------------- Prompt improvement (10)
    first_run = coding_runs[0] if coding_runs else None
    best_run_rate = max((_pass_rate(r) for r in coding_runs), default=0.0)
    reached_all = any(r.total and r.passed == r.total for r in coding_runs)
    eff_details = []
    if not prompts:
        eff = 0.0
        eff_details.append("No prompts submitted -> 0.")
    elif len(prompts) == 1:
        eff = 5.0 if reached_all else 0.0
        eff_details.append(
            "Single prompt produced code that passed all tests -> full 5 (no refinement needed)."
            if reached_all else "Single prompt and tests never fully passed: no refinement attempted -> 0."
        )
    else:
        first_q = scored[0][1]["total"]
        q_gain = pq_points - first_q
        eff = 0.0
        if q_gain > 0:
            eff += 2.5
            eff_details.append(f"Prompt quality improved from {first_q} to {pq_points} (+2.5).")
        else:
            eff_details.append(f"Prompt quality did not improve over the first prompt ({first_q}) (+0).")
        first_rate = _pass_rate(first_run)
        if reached_all or best_run_rate > first_rate:
            eff += 2.5
            eff_details.append(
                f"Test pass rate improved from {first_rate:.0%} to {best_run_rate:.0%} after refinement (+2.5)."
            )
        else:
            eff_details.append("Test pass rate did not improve after refinement (+0).")

    dupes = 0
    for i, p in enumerate(prompts):
        if any(similarity(p.prompt_text, q.prompt_text) >= imp_cfg["similarity_threshold"] for q in prompts[:i]):
            dupes += 1
    cache_hits = sum(1 for p in all_prompts if p.is_cached)
    extra = max(0, len(prompts) - imp_cfg["max_efficient_prompts"])
    if prompts:
        efficiency = max(0.0, 5.0 - 1.0 * dupes - 0.5 * extra - 0.5 * cache_hits)
    else:
        efficiency = 0.0
    eff_expl = (
        f"5 - 1 x {dupes} near-duplicate prompt(s) - 0.5 x {extra} prompt(s) beyond {imp_cfg['max_efficient_prompts']} "
        f"- 0.5 x {cache_hits} repeated identical request(s) = {efficiency}"
        if prompts else "No prompts -> 0."
    )
    pi_points = eff + efficiency
    pi = {
        "points": pi_points,
        "max": 10,
        "effective_refinement": {"points": eff, "max": 5, "explanation": " ".join(eff_details)},
        "efficient_refinement": {"points": efficiency, "max": 5, "explanation": eff_expl,
                                 "near_duplicates": dupes, "prompts": len(prompts), "cache_hits": cache_hits},
    }

    # ---------------- Test cases (30)
    qualifying = next((r for r in coding_runs if r.total and r.passed == r.total), None)
    if qualifying is None and coding_runs:
        qualifying = max(coding_runs, key=lambda r: (_pass_rate(r), r.run_number))
    if qualifying:
        tc_points = round(30 * qualifying.passed / qualifying.total, 2) if qualifying.total else 0.0
        tc = {
            "points": tc_points, "max": 30, "run_number": qualifying.run_number,
            "passed": qualifying.passed, "total": qualifying.total,
            "public": f"{qualifying.public_passed}/{qualifying.public_total}",
            "hidden": f"{qualifying.hidden_passed}/{qualifying.hidden_total}",
            "explanation": f"Run #{qualifying.run_number}: 30 x {qualifying.passed}/{qualifying.total} = {tc_points}"
                           + (" (first run where all tests passed)." if qualifying.passed == qualifying.total else " (best run)."),
        }
    else:
        tc_points = 0.0
        tc = {"points": 0.0, "max": 30, "explanation": "Tests were never run -> 0."}

    # ---------------- Debugging (20)
    bug = session.bug_injection
    if bug is None:
        dbg_points = 0.0
        dbg = {"points": 0.0, "max": 20, "explanation": "Debugging stage was not reached (all tests must pass first).",
               "identification": {"points": 0, "max": 10}, "fix": {"points": 0, "max": 10}}
    else:
        loc = 5.0 if bug.location_identified else 0.0
        exp = 5.0 if bug.explanation_matched else 0.0
        last_debug = debug_runs[-1] if debug_runs else None
        if last_debug and last_debug.debug_total:
            fix_pts = round(10 * last_debug.debug_passed / last_debug.debug_total, 2)
            fix_expl = f"Latest debug submission: 10 x {last_debug.debug_passed}/{last_debug.debug_total} debug tests = {fix_pts}"
        else:
            fix_pts = 0.0
            fix_expl = "No debugging fix was submitted -> 0."
        dbg_points = loc + exp + fix_pts
        dbg = {
            "points": dbg_points, "max": 20,
            "identification": {
                "points": loc + exp, "max": 10,
                "location": {"points": loc, "max": 5,
                             "explanation": "The faulty line was changed in the fix." if loc else "The faulty line was not changed."},
                "explanation": {"points": exp, "max": 5,
                                "explanation": "The written explanation describes the defect." if exp
                                else "The written explanation is missing or does not describe the defect."},
            },
            "fix": {"points": fix_pts, "max": 10, "explanation": fix_expl},
            "explanation": f"Identification {loc + exp}/10 + fix {fix_pts}/10 = {dbg_points}",
        }

    total = round(pq_points + pi_points + tc_points + dbg_points, 2)
    return {
        "prompt_quality": pq,
        "prompt_improvement": pi,
        "test_cases": tc,
        "debugging": dbg,
        "total": total,
        "max": 100,
        "formula": f"{pq_points} + {pi_points} + {tc_points} + {dbg_points} = {total}",
    }


def persist_score(db, session):
    from ..models import Score, utcnow

    result = calculate_score(session)
    score = session.score
    if score is None:
        score = Score(session_id=session.id)
        db.add(score)
        session.score = score
    score.prompt_quality = result["prompt_quality"]["points"]
    score.prompt_improvement = result["prompt_improvement"]["points"]
    score.test_cases = result["test_cases"]["points"]
    score.debugging = result["debugging"]["points"]
    score.total = result["total"]
    score.breakdown = result
    score.calculated_at = utcnow()
    return score
