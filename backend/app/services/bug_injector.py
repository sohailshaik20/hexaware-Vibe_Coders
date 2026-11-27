"""Deterministic, reproducible bug injection.

Given the candidate's passing code and a seed (the session id), the injector builds an
ordered list of candidate mutations and picks the FIRST one that actually breaks at least
one debugging test (verified by running it in the sandbox). Same code + same seed
=> same bug, every time.

Order: the challenge's preferred operators (its "known deterministic bug") first,
then the generic operators rotated by `seed`.
If no mutation of the candidate's code breaks a debug test, the challenge's reference
solution with its known bug is used instead (strategy="reference_fallback").

The chosen mutation (operator, line, snippets) is stored in bug_injections and is
NEVER sent to the candidate.
"""
from __future__ import annotations

import ast
import difflib
import re
from dataclasses import dataclass, field
from typing import Callable

KEYWORDS: dict[str, list[str]] = {
    "remove_dedup": ["duplicate", "unique", "distinct", "set(", "set ", "dedup", "repeated"],
    "flip_comparison": ["comparison", "operator", ">=", "<=", "greater", "less", "strict", "equal", "condition"],
    "off_by_one_index": ["index", "off-by-one", "off by one", "position", "element"],
    "wrong_initial_value": ["initial", "inf", "infinity", "negative", "initialize", "initialise", "start value", "starting value"],
    "swap_min_max": ["max", "min", "maximum", "minimum", "largest", "smallest"],
    "boundary_constant": ["boundary", "length", "len", "threshold", "fewer", "less than", "edge", "count"],
    "reverse_sort": ["sort", "order", "reverse", "descending", "ascending"],
}

GENERIC_ORDER = [
    "flip_comparison",
    "off_by_one_index",
    "remove_dedup",
    "wrong_initial_value",
    "boundary_constant",
    "swap_min_max",
    "reverse_sort",
]


@dataclass
class Mutation:
    operator: str
    line_number: int
    original_snippet: str
    mutated_snippet: str
    buggy_code: str
    keywords: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- Python (AST based)

def _replace_segment(source: str, node: ast.AST, new_text: str) -> str:
    lines = source.splitlines(keepends=True)
    offsets = [0]
    for ln in lines:
        offsets.append(offsets[-1] + len(ln))
    # ast col offsets are UTF-8 byte offsets; convert per line
    def char_index(lineno: int, col: int) -> int:
        line = lines[lineno - 1]
        return offsets[lineno - 1] + len(line.encode("utf-8")[:col].decode("utf-8", errors="ignore"))

    start = char_index(node.lineno, node.col_offset)
    end = char_index(node.end_lineno, node.end_col_offset)
    return source[:start] + new_text + source[end:]


_FLIP = {ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Lt: ast.LtE, ast.LtE: ast.Lt}


def _py_candidates(source: str) -> dict[str, list[tuple[ast.AST, str]]]:
    """Return operator -> list of (node, replacement_text) in source order."""
    tree = ast.parse(source)
    found: dict[str, list[tuple[ast.AST, str]]] = {k: [] for k in KEYWORDS}
    nodes = sorted(
        (n for n in ast.walk(tree) if hasattr(n, "lineno")),
        key=lambda n: (n.lineno, n.col_offset),
    )
    for node in nodes:
        seg = ast.get_source_segment(source, node)
        if seg is None:
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "set" and len(node.args) == 1:
                found["remove_dedup"].append((node, ast.get_source_segment(source, node.args[0]) or ""))
            if node.func.id in ("max", "min"):
                other = "min" if node.func.id == "max" else "max"
                found["swap_min_max"].append((node, other + seg[len(node.func.id):]))
            if node.func.id == "float" and len(node.args) == 1 and isinstance(node.args[0], ast.Constant) \
                    and str(node.args[0].value).lower() in ("-inf", "inf", "+inf"):
                found["wrong_initial_value"].append((node, "0"))
            for kw in node.keywords:
                if kw.arg == "reverse" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, bool):
                    new = ast.Call(func=node.func, args=node.args, keywords=[
                        ast.keyword(arg=k.arg, value=ast.Constant(not k.value.value)) if k is kw else k
                        for k in node.keywords
                    ])
                    found["reverse_sort"].append((node, ast.unparse(new)))
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _FLIP:
            mutated = ast.Compare(left=node.left, ops=[_FLIP[type(node.ops[0])]()], comparators=node.comparators)
            found["flip_comparison"].append((node, ast.unparse(mutated)))
            comp = node.comparators[0]
            if isinstance(comp, ast.Constant) and isinstance(comp.value, int) and not isinstance(comp.value, bool):
                mutated2 = ast.Compare(left=node.left, ops=node.ops, comparators=[ast.Constant(comp.value + 1)])
                found["boundary_constant"].append((node, ast.unparse(mutated2)))
        if isinstance(node, ast.Subscript):
            sl = node.slice
            val = None
            if isinstance(sl, ast.Constant) and isinstance(sl.value, int) and not isinstance(sl.value, bool):
                val = sl.value
            elif isinstance(sl, ast.UnaryOp) and isinstance(sl.op, ast.USub) and isinstance(sl.operand, ast.Constant) \
                    and isinstance(sl.operand.value, int):
                val = -sl.operand.value
            if val is not None:
                mutated = ast.Subscript(value=node.value, slice=ast.Constant(val + 1), ctx=node.ctx)
                found["off_by_one_index"].append((node, ast.unparse(mutated)))
    return found


def python_mutations(source: str, operator_order: list[str]) -> list[Mutation]:
    try:
        found = _py_candidates(source)
    except SyntaxError:
        return []
    out: list[Mutation] = []
    seen: set[str] = set()
    for op in operator_order:
        for node, replacement in found.get(op, []):
            original = ast.get_source_segment(source, node) or ""
            if not replacement or replacement == original:
                continue
            buggy = _replace_segment(source, node, replacement)
            if buggy in seen or buggy == source:
                continue
            try:
                ast.parse(buggy)
            except SyntaxError:
                continue
            seen.add(buggy)
            out.append(Mutation(op, node.lineno, original, replacement, buggy, KEYWORDS[op]))
    return out


# ---------------------------------------------------------------- JavaScript (pattern based)

def _js_rules() -> dict[str, list[tuple[re.Pattern, Callable[[re.Match], str]]]]:
    return {
        "remove_dedup": [(re.compile(r"new Set\(([^()]+)\)"), lambda m: m.group(1))],
        "flip_comparison": [
            (re.compile(r"(?<![=!<>\-])(>=|<=)"), lambda m: m.group(1)[0]),
            (re.compile(r"(?<![=!<>\-])(>|<)(?![=>])"), lambda m: m.group(1) + "="),
        ],
        "off_by_one_index": [
            (re.compile(r"\.at\((-?\d+)\)"), lambda m: f".at({int(m.group(1)) + 1})"),
            (re.compile(r"\[(\d+)\]"), lambda m: f"[{int(m.group(1)) + 1}]"),
        ],
        "wrong_initial_value": [(re.compile(r"-Infinity|Number\.NEGATIVE_INFINITY"), lambda m: "0")],
        "boundary_constant": [(re.compile(r"(\.length\s*[<>]=?\s*)(\d+)"), lambda m: f"{m.group(1)}{int(m.group(2)) + 1}")],
        "swap_min_max": [(re.compile(r"Math\.(max|min)\b"), lambda m: "Math.min" if m.group(1) == "max" else "Math.max")],
        "reverse_sort": [
            (re.compile(r"\(a,\s*b\)\s*=>\s*b\s*-\s*a"), lambda m: "(a, b) => a - b"),
            (re.compile(r"\(a,\s*b\)\s*=>\s*a\s*-\s*b"), lambda m: "(a, b) => b - a"),
        ],
    }


def javascript_mutations(source: str, operator_order: list[str]) -> list[Mutation]:
    rules = _js_rules()
    out: list[Mutation] = []
    seen: set[str] = set()
    for op in operator_order:
        for pattern, repl in rules.get(op, []):
            for m in pattern.finditer(source):
                new = repl(m)
                buggy = source[: m.start()] + new + source[m.end():]
                if buggy == source or buggy in seen:
                    continue
                seen.add(buggy)
                line = source.count("\n", 0, m.start()) + 1
                out.append(Mutation(op, line, m.group(0), new, buggy, KEYWORDS[op]))
    return out


# ---------------------------------------------------------------- public API

def operator_order(preferred: list[str], seed: int) -> list[str]:
    rest = [o for o in GENERIC_ORDER if o not in preferred]
    if rest:
        k = seed % len(rest)
        rest = rest[k:] + rest[:k]
    return [o for o in preferred if o in KEYWORDS] + rest


def candidate_mutations(language: str, code: str, preferred: list[str], seed: int) -> list[Mutation]:
    order = operator_order(preferred, seed)
    if language == "python":
        return python_mutations(code, order)
    return javascript_mutations(code, order)


def changed_lines(buggy_code: str, fixed_code: str) -> set[int]:
    """1-based line numbers of buggy_code that the candidate changed or deleted."""
    a = buggy_code.splitlines()
    b = fixed_code.splitlines()
    changed: set[int] = set()
    for tag, i1, i2, _j1, _j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag in ("replace", "delete"):
            changed.update(range(i1 + 1, i2 + 1))
        elif tag == "insert":
            changed.update({i1, i1 + 1})
    return changed


def explanation_matches(explanation: str, keywords: list[str]) -> bool:
    text = (explanation or "").lower()
    if len(text.strip()) < 10:
        return False
    return any(k.lower() in text for k in keywords)
