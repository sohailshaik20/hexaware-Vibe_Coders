"""Sample challenges. Challenge 1 is the minimum-scope demonstration."""

# ---------------------------------------------------------------- Challenge 1

C1_PY_REF = '''import sys


def second_largest_unique(nums):
    unique = sorted(set(nums), reverse=True)
    if len(unique) < 2:
        return None
    return unique[1]


def main():
    data = sys.stdin.read().split()
    if not data:
        print("NONE")
        return
    n = int(data[0])
    nums = list(map(int, data[1:1 + n]))
    result = second_largest_unique(nums)
    print("NONE" if result is None else result)


if __name__ == "__main__":
    main()
'''

C1_PY_NAIVE = '''import sys

data = sys.stdin.read().split()
nums = list(map(int, data[1:]))
nums.sort()
print(nums[-2])
'''

C1_PY_BUGGY = C1_PY_REF.replace("sorted(set(nums), reverse=True)", "sorted(nums, reverse=True)")

C1_JS_REF = '''const data = require("fs").readFileSync(0, "utf8").trim().split(/\\s+/).filter(Boolean);

function secondLargestUnique(nums) {
  const unique = [...new Set(nums)].sort((a, b) => b - a);
  if (unique.length < 2) return null;
  return unique[1];
}

if (data.length === 0) {
  console.log("NONE");
} else {
  const n = parseInt(data[0], 10);
  const nums = data.slice(1, 1 + n).map(Number);
  const result = secondLargestUnique(nums);
  console.log(result === null ? "NONE" : String(result));
}
'''

C1_JS_NAIVE = '''const data = require("fs").readFileSync(0, "utf8").trim().split(/\\s+/).map(Number);
const nums = data.slice(1).sort((a, b) => a - b);
console.log(String(nums[nums.length - 2]));
'''

C1_JS_BUGGY = C1_JS_REF.replace("[...new Set(nums)]", "[...nums]")

_big = [(i * 7919) % 1000 for i in range(1000)] + [999, 999]
C1_BIG_INPUT = f"{len(_big)}\n" + " ".join(map(str, _big))

CHALLENGE_1 = {
    "slug": "second-largest-unique",
    "title": "Second-Largest Unique Number",
    "difficulty": "easy",
    "description": (
        "Given a list of integers, return the second-largest **unique** (distinct) value.\n\n"
        "Duplicates count only once: in `[5, 5, 3]` the distinct values are `5` and `3`, so the answer is `3`.\n"
        "If the list contains fewer than two distinct values (including an empty list), print `NONE`."
    ),
    "input_format": "Line 1: an integer n (0 <= n <= 100000).\nLine 2: n space-separated integers (may be missing when n = 0).",
    "output_format": "A single line: the second-largest distinct integer, or NONE if it does not exist.",
    "constraints": "0 <= n <= 10^5; each value -10^9 <= a[i] <= 10^9. Aim for O(n log n) or better. Read from standard input, write to standard output.",
    "examples": [
        {"input": "5\n3 1 4 4 5", "output": "4", "explanation": "Distinct values: 5, 4, 3, 1 -> second largest is 4."},
        {"input": "4\n10 10 9 8", "output": "9", "explanation": "10 appears twice but counts once."},
        {"input": "3\n7 7 7", "output": "NONE", "explanation": "Only one distinct value."},
    ],
    "supported_languages": ["python", "javascript"],
    "time_limit_minutes": 45,
    "token_budget": 12000,
    "starter_code": {
        "python": "import sys\n\n\ndef main():\n    data = sys.stdin.read().split()\n    # TODO: implement\n\n\nif __name__ == \"__main__\":\n    main()\n",
        "javascript": "const data = require(\"fs\").readFileSync(0, \"utf8\").trim().split(/\\s+/);\n// TODO: implement\n",
    },
    "reference_solution": {"python": C1_PY_REF, "javascript": C1_JS_REF},
    "mock_naive_solution": {"python": C1_PY_NAIVE, "javascript": C1_JS_NAIVE},
    "bug_config": {
        "description": "Known deterministic bug: the de-duplication step is removed (set() dropped), so duplicates of the maximum are returned as the 'second largest'.",
        "preferred_operators": ["remove_dedup", "flip_comparison", "off_by_one_index"],
        "fallback": {
            "python": {"operator": "remove_dedup", "line_number": 5, "buggy_code": C1_PY_BUGGY,
                       "original_snippet": "set(nums)", "mutated_snippet": "nums",
                       "keywords": ["duplicate", "unique", "distinct", "set", "dedup", "repeated"]},
            "javascript": {"operator": "remove_dedup", "line_number": 4, "buggy_code": C1_JS_BUGGY,
                           "original_snippet": "new Set(nums)", "mutated_snippet": "nums",
                           "keywords": ["duplicate", "unique", "distinct", "set", "dedup", "repeated"]},
        },
    },
    "rubric": {
        "problem_understanding": {
            "labels": ["mentions 'second'", "mentions largest/maximum", "mentions unique/distinct values"],
            "groups": [["second"], ["largest", "maximum", "biggest", "highest", "max"],
                       ["unique", "distinct", "different values", "dedup", "remove duplicates"]],
        },
        "io_requirements": {
            "labels": ["input source (stdin)", "input layout (n then numbers)", "output format (print / NONE)"],
            "groups": [["stdin", "standard input", "input", "read"],
                       ["first line", "line 1", "n integers", "count", "space-separated", "space separated", "two lines", "second line"],
                       ["print", "output", "stdout", "none"]],
        },
        "edge_cases": {
            "labels": ["empty list", "duplicates", "all values equal / single value", "negative numbers"],
            "groups": [["empty", "n = 0", "n=0", "no numbers", "zero elements"],
                       ["duplicate", "repeated", "same value", "appears twice"],
                       ["all equal", "all the same", "identical", "single", "one element", "only one", "fewer than two", "less than two", "one distinct"],
                       ["negative"]],
        },
        "constraints": {
            "labels": ["input size (10^5)", "value range (10^9)", "efficiency / complexity", "NONE behaviour when no answer"],
            "groups": [["10^5", "100000", "large input", "1e5"],
                       ["10^9", "1e9", "range", "big values", "large values"],
                       ["o(n", "efficient", "complexity", "linear", "performance", "fast"],
                       ["none", "does not exist", "doesn't exist", "no second", "not exist"]],
        },
        "improvement": {"similarity_threshold": 0.75, "max_efficient_prompts": 4},
    },
    "test_cases": [
        {"kind": "public", "name": "Basic example", "input_data": "5\n3 1 4 4 5", "expected_output": "4"},
        {"kind": "public", "name": "Duplicate maximum", "input_data": "4\n10 10 9 8", "expected_output": "9"},
        {"kind": "public", "name": "All equal", "input_data": "3\n7 7 7", "expected_output": "NONE"},
        {"kind": "hidden", "name": "Single element", "input_data": "1\n42", "expected_output": "NONE"},
        {"kind": "hidden", "name": "Empty list", "input_data": "0\n", "expected_output": "NONE"},
        {"kind": "hidden", "name": "Negatives with duplicates", "input_data": "6\n-5 -1 -3 -1 -2 -5", "expected_output": "-2"},
        {"kind": "hidden", "name": "Two values", "input_data": "2\n100 -100", "expected_output": "-100"},
        {"kind": "hidden", "name": "Large input", "input_data": C1_BIG_INPUT, "expected_output": "998"},
        {"kind": "hidden", "name": "Extreme values", "input_data": "5\n1000000000 -1000000000 999999999 1000000000 0", "expected_output": "999999999"},
        {"kind": "debug", "name": "Pairs of duplicates", "input_data": "6\n9 9 8 8 7 7", "expected_output": "8"},
        {"kind": "debug", "name": "Exactly two distinct", "input_data": "2\n3 5", "expected_output": "3"},
        {"kind": "debug", "name": "Ascending", "input_data": "4\n1 2 3 4", "expected_output": "3"},
        {"kind": "debug", "name": "All negative", "input_data": "3\n-1 -1 -2", "expected_output": "-2"},
        {"kind": "debug", "name": "Descending", "input_data": "5\n5 4 3 2 1", "expected_output": "4"},
        {"kind": "debug", "name": "Single", "input_data": "1\n8", "expected_output": "NONE"},
    ],
}

# ---------------------------------------------------------------- Challenge 2

C2_PY_REF = '''import sys


def longest_run(nums):
    values = sorted(set(nums))
    if not values:
        return 0
    best = current = 1
    for i in range(1, len(values)):
        if values[i] - values[i - 1] == 1:
            current += 1
        else:
            current = 1
        best = max(best, current)
    return best


def main():
    data = sys.stdin.read().split()
    n = int(data[0]) if data else 0
    nums = list(map(int, data[1:1 + n]))
    print(longest_run(nums))


if __name__ == "__main__":
    main()
'''

C2_PY_NAIVE = '''import sys

data = sys.stdin.read().split()
nums = sorted(map(int, data[1:]))
best = cur = 1
for a, b in zip(nums, nums[1:]):
    cur = cur + 1 if b == a + 1 else 1
    best = max(best, cur)
print(best)
'''

C2_JS_REF = '''const data = require("fs").readFileSync(0, "utf8").trim().split(/\\s+/).filter(Boolean);
const n = data.length ? parseInt(data[0], 10) : 0;
const nums = data.slice(1, 1 + n).map(Number);
const values = [...new Set(nums)].sort((a, b) => a - b);
let best = values.length ? 1 : 0;
let current = 1;
for (let i = 1; i < values.length; i++) {
  current = values[i] - values[i - 1] === 1 ? current + 1 : 1;
  best = Math.max(best, current);
}
console.log(String(best));
'''

C2_JS_NAIVE = '''const data = require("fs").readFileSync(0, "utf8").trim().split(/\\s+/).map(Number);
const nums = data.slice(1).sort((a, b) => a - b);
let best = 1, cur = 1;
for (let i = 1; i < nums.length; i++) {
  cur = nums[i] === nums[i - 1] + 1 ? cur + 1 : 1;
  best = Math.max(best, cur);
}
console.log(String(best));
'''

_run_big = list(range(2000, 3500)) + list(range(999, -1, -1)) + [2500, 10, 3499]
C2_BIG_INPUT = f"{len(_run_big)}\n" + " ".join(map(str, _run_big))

CHALLENGE_2 = {
    "slug": "longest-consecutive-run",
    "title": "Longest Consecutive Run",
    "difficulty": "medium",
    "description": (
        "Given an unsorted list of integers, find the length of the longest run of consecutive integers "
        "(x, x+1, x+2, ...) that can be formed from its values. The values may appear in any order and "
        "duplicates count only once. An empty list has a longest run of 0."
    ),
    "input_format": "Line 1: an integer n (0 <= n <= 100000).\nLine 2: n space-separated integers (may be missing when n = 0).",
    "output_format": "A single integer: the length of the longest consecutive run.",
    "constraints": "0 <= n <= 10^5; -10^9 <= a[i] <= 10^9. O(n log n) or better.",
    "examples": [
        {"input": "6\n100 4 200 1 3 2", "output": "4", "explanation": "1, 2, 3, 4 form a run of length 4."},
        {"input": "5\n1 2 2 3 4", "output": "4", "explanation": "The duplicate 2 counts once: 1, 2, 3, 4."},
    ],
    "supported_languages": ["python", "javascript"],
    "time_limit_minutes": 45,
    "token_budget": 12000,
    "starter_code": {
        "python": "import sys\n\n\ndef main():\n    data = sys.stdin.read().split()\n    # TODO: implement\n\n\nif __name__ == \"__main__\":\n    main()\n",
        "javascript": "const data = require(\"fs\").readFileSync(0, \"utf8\").trim().split(/\\s+/);\n// TODO: implement\n",
    },
    "reference_solution": {"python": C2_PY_REF, "javascript": C2_JS_REF},
    "mock_naive_solution": {"python": C2_PY_NAIVE, "javascript": C2_JS_NAIVE},
    "bug_config": {
        "description": "Known deterministic bug: de-duplication is removed, so a repeated value (difference 0) breaks the run.",
        "preferred_operators": ["remove_dedup", "swap_min_max", "flip_comparison"],
        "fallback": {
            "python": {"operator": "remove_dedup", "line_number": 5,
                       "buggy_code": C2_PY_REF.replace("sorted(set(nums))", "sorted(nums)"),
                       "original_snippet": "set(nums)", "mutated_snippet": "nums",
                       "keywords": ["duplicate", "unique", "distinct", "set", "dedup", "repeated"]},
            "javascript": {"operator": "remove_dedup", "line_number": 4,
                           "buggy_code": C2_JS_REF.replace("[...new Set(nums)]", "[...nums]"),
                           "original_snippet": "new Set(nums)", "mutated_snippet": "nums",
                           "keywords": ["duplicate", "unique", "distinct", "set", "dedup", "repeated"]},
        },
    },
    "rubric": {
        "problem_understanding": {
            "labels": ["consecutive integers", "longest run / length", "values in any order"],
            "groups": [["consecutive", "sequence of integers", "run"],
                       ["longest", "maximum length", "max length", "length of the longest"],
                       ["any order", "unsorted", "order does not matter", "not sorted", "unordered"]],
        },
        "io_requirements": {
            "labels": ["input source (stdin)", "input layout (n then numbers)", "output (print the length)"],
            "groups": [["stdin", "standard input", "input", "read"],
                       ["first line", "n integers", "count", "space-separated", "space separated", "second line"],
                       ["print", "output", "stdout"]],
        },
        "edge_cases": {
            "labels": ["empty list", "duplicates", "negative numbers", "single element"],
            "groups": [["empty", "n = 0", "n=0", "no numbers"], ["duplicate", "repeated", "same value"],
                       ["negative"], ["single", "one element", "only one"]],
        },
        "constraints": {
            "labels": ["input size (10^5)", "value range (10^9)", "efficiency / complexity"],
            "groups": [["10^5", "100000", "large input", "1e5"], ["10^9", "1e9", "range", "large values"],
                       ["o(n", "efficient", "complexity", "linear", "fast"]],
        },
        "improvement": {"similarity_threshold": 0.75, "max_efficient_prompts": 4},
    },
    "test_cases": [
        {"kind": "public", "name": "Classic example", "input_data": "6\n100 4 200 1 3 2", "expected_output": "4"},
        {"kind": "public", "name": "Duplicate inside run", "input_data": "5\n1 2 2 3 4", "expected_output": "4"},
        {"kind": "public", "name": "Empty list", "input_data": "0\n", "expected_output": "0"},
        {"kind": "hidden", "name": "Single value", "input_data": "1\n7", "expected_output": "1"},
        {"kind": "hidden", "name": "Crosses zero", "input_data": "5\n-2 -1 0 1 5", "expected_output": "4"},
        {"kind": "hidden", "name": "No neighbours", "input_data": "4\n10 30 20 40", "expected_output": "1"},
        {"kind": "hidden", "name": "All identical", "input_data": "6\n5 5 5 5 5 5", "expected_output": "1"},
        {"kind": "hidden", "name": "Large input", "input_data": C2_BIG_INPUT, "expected_output": "1500"},
        {"kind": "hidden", "name": "Extreme values", "input_data": "3\n1000000000 999999999 -1000000000", "expected_output": "2"},
        {"kind": "debug", "name": "Duplicate in middle", "input_data": "4\n1 2 2 3", "expected_output": "3"},
        {"kind": "debug", "name": "Every value twice", "input_data": "6\n1 1 2 2 3 3", "expected_output": "3"},
        {"kind": "debug", "name": "Short pair", "input_data": "5\n9 1 4 7 3", "expected_output": "2"},
        {"kind": "debug", "name": "Negatives", "input_data": "3\n-1 0 1", "expected_output": "3"},
        {"kind": "debug", "name": "Pair of equals", "input_data": "2\n5 5", "expected_output": "1"},
        {"kind": "debug", "name": "Single", "input_data": "1\n42", "expected_output": "1"},
    ],
}

# ---------------------------------------------------------------- Challenge 3

C3_PY_REF = '''import sys


def merge(intervals):
    intervals.sort(key=lambda iv: iv[0])
    merged = []
    for start, end in intervals:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def main():
    data = sys.stdin.read().split()
    n = int(data[0]) if data else 0
    nums = list(map(int, data[1:1 + 2 * n]))
    intervals = [[nums[i], nums[i + 1]] for i in range(0, len(nums), 2)]
    for start, end in merge(intervals):
        print(start, end)


if __name__ == "__main__":
    main()
'''

C3_PY_NAIVE = '''import sys

data = sys.stdin.read().split()
n = int(data[0])
pairs = [(int(data[1 + 2 * i]), int(data[2 + 2 * i])) for i in range(n)]
out = []
for s, e in pairs:
    if out and s < out[-1][1]:
        out[-1] = (out[-1][0], e)
    else:
        out.append((s, e))
for s, e in out:
    print(s, e)
'''

C3_JS_REF = '''const data = require("fs").readFileSync(0, "utf8").trim().split(/\\s+/).filter(Boolean).map(Number);
const n = data.length ? data[0] : 0;
const intervals = [];
for (let i = 0; i < n; i++) intervals.push([data[1 + 2 * i], data[2 + 2 * i]]);
intervals.sort((a, b) => a[0] - b[0]);
const merged = [];
for (const [start, end] of intervals) {
  if (merged.length > 0 && start <= merged.at(-1)[1]) {
    merged.at(-1)[1] = Math.max(merged.at(-1)[1], end);
  } else {
    merged.push([start, end]);
  }
}
if (merged.length) console.log(merged.map(([s, e]) => `${s} ${e}`).join("\\n"));
'''

C3_JS_NAIVE = '''const data = require("fs").readFileSync(0, "utf8").trim().split(/\\s+/).map(Number);
const out = [];
for (let i = 0; i < data[0]; i++) {
  const s = data[1 + 2 * i], e = data[2 + 2 * i];
  if (out.length && s < out[out.length - 1][1]) out[out.length - 1][1] = e;
  else out.push([s, e]);
}
out.forEach(([s, e]) => console.log(s + " " + e));
'''

_chain = [(2 * i, 2 * i + 2) for i in range(999, -1, -1)]
C3_BIG_INPUT = f"{len(_chain)}\n" + "\n".join(f"{a} {b}" for a, b in _chain)

CHALLENGE_3 = {
    "slug": "merge-overlapping-intervals",
    "title": "Merge Overlapping Intervals",
    "difficulty": "medium",
    "description": (
        "You are given n closed intervals [start, end]. Merge every group of overlapping intervals and print "
        "the result sorted by start. Intervals that only touch (one ends exactly where the next starts) also "
        "merge. The input is not sorted, and one interval may lie completely inside another."
    ),
    "input_format": "Line 1: an integer n (0 <= n <= 100000).\nNext n lines: two integers `start end` with start <= end.",
    "output_format": "One merged interval per line as `start end`, in increasing order of start. Print nothing when n = 0.",
    "constraints": "0 <= n <= 10^5; -10^9 <= start <= end <= 10^9. O(n log n) expected.",
    "examples": [
        {"input": "4\n1 3\n2 6\n8 10\n15 18", "output": "1 6\n8 10\n15 18", "explanation": "[1,3] and [2,6] overlap."},
        {"input": "2\n1 4\n4 5", "output": "1 5", "explanation": "Touching intervals merge."},
    ],
    "supported_languages": ["python", "javascript"],
    "time_limit_minutes": 60,
    "token_budget": 15000,
    "starter_code": {
        "python": "import sys\n\n\ndef main():\n    data = sys.stdin.read().split()\n    # TODO: implement\n\n\nif __name__ == \"__main__\":\n    main()\n",
        "javascript": "const data = require(\"fs\").readFileSync(0, \"utf8\").trim().split(/\\s+/);\n// TODO: implement\n",
    },
    "reference_solution": {"python": C3_PY_REF, "javascript": C3_JS_REF},
    "mock_naive_solution": {"python": C3_PY_NAIVE, "javascript": C3_JS_NAIVE},
    "bug_config": {
        "description": "Known deterministic bug: the overlap check becomes strict (< instead of <=), so touching intervals are no longer merged.",
        "preferred_operators": ["flip_comparison", "swap_min_max", "off_by_one_index"],
        "fallback": {
            "python": {"operator": "flip_comparison", "line_number": 8,
                       "buggy_code": C3_PY_REF.replace("start <= merged[-1][1]", "start < merged[-1][1]"),
                       "original_snippet": "start <= merged[-1][1]", "mutated_snippet": "start < merged[-1][1]",
                       "keywords": ["touch", "comparison", "<=", "strict", "equal", "adjacent", "boundary", "overlap"]},
            "javascript": {"operator": "flip_comparison", "line_number": 8,
                           "buggy_code": C3_JS_REF.replace("start <= merged.at(-1)[1]", "start < merged.at(-1)[1]"),
                           "original_snippet": "start <= merged.at(-1)[1]", "mutated_snippet": "start < merged.at(-1)[1]",
                           "keywords": ["touch", "comparison", "<=", "strict", "equal", "adjacent", "boundary", "overlap"]},
        },
    },
    "rubric": {
        "problem_understanding": {
            "labels": ["merge intervals", "overlapping", "touching intervals merge"],
            "groups": [["merge", "combine"], ["overlap", "intersect"],
                       ["touch", "adjacent", "share an endpoint", "end equals", "inclusive"]],
        },
        "io_requirements": {
            "labels": ["input source (stdin)", "input layout (n then start end lines)", "output one interval per line"],
            "groups": [["stdin", "standard input", "input", "read"],
                       ["first line", "n intervals", "each line", "start end", "pairs"],
                       ["print", "output", "one per line", "stdout"]],
        },
        "edge_cases": {
            "labels": ["no intervals", "unsorted input", "nested intervals", "negative values"],
            "groups": [["empty", "n = 0", "n=0", "no intervals"], ["unsorted", "any order", "not sorted", "sort"],
                       ["contained", "nested", "inside another", "fully covered"], ["negative"]],
        },
        "constraints": {
            "labels": ["input size (10^5)", "efficiency", "output sorted by start"],
            "groups": [["10^5", "100000", "large input", "1e5"],
                       ["o(n log n)", "efficient", "complexity", "fast"],
                       ["sorted by start", "ascending", "increasing start", "increasing order"]],
        },
        "improvement": {"similarity_threshold": 0.75, "max_efficient_prompts": 4},
    },
    "test_cases": [
        {"kind": "public", "name": "Classic example", "input_data": "4\n1 3\n2 6\n8 10\n15 18", "expected_output": "1 6\n8 10\n15 18"},
        {"kind": "public", "name": "Touching intervals", "input_data": "2\n1 4\n4 5", "expected_output": "1 5"},
        {"kind": "public", "name": "Unsorted, no overlap", "input_data": "3\n5 7\n1 2\n3 4", "expected_output": "1 2\n3 4\n5 7"},
        {"kind": "hidden", "name": "No intervals", "input_data": "0\n", "expected_output": ""},
        {"kind": "hidden", "name": "Single point", "input_data": "1\n3 3", "expected_output": "3 3"},
        {"kind": "hidden", "name": "Nested", "input_data": "3\n1 10\n2 3\n4 5", "expected_output": "1 10"},
        {"kind": "hidden", "name": "Negatives and touching", "input_data": "4\n-5 -1\n-3 2\n7 9\n9 12", "expected_output": "-5 2\n7 12"},
        {"kind": "hidden", "name": "Duplicates", "input_data": "2\n1 2\n1 2", "expected_output": "1 2"},
        {"kind": "hidden", "name": "Long reversed chain", "input_data": C3_BIG_INPUT, "expected_output": "0 2000"},
        {"kind": "debug", "name": "Touch merge", "input_data": "2\n1 2\n2 3", "expected_output": "1 3"},
        {"kind": "debug", "name": "Extend past nested", "input_data": "3\n1 10\n2 3\n4 12", "expected_output": "1 12"},
        {"kind": "debug", "name": "Fully contained", "input_data": "2\n1 10\n2 3", "expected_output": "1 10"},
        {"kind": "debug", "name": "Needs sorting", "input_data": "3\n6 8\n1 3\n2 4", "expected_output": "1 4\n6 8"},
        {"kind": "debug", "name": "Zero-length twins", "input_data": "2\n0 0\n0 0", "expected_output": "0 0"},
    ],
}

CHALLENGES = [CHALLENGE_1, CHALLENGE_2, CHALLENGE_3]
