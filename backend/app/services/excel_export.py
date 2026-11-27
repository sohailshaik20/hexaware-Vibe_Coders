"""Scorecard workbook (openpyxl): 5 sheets with formatting, filters and calculated totals."""
from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .scoring import score_prompt

HEADER_FILL = PatternFill("solid", fgColor="0F766E")
HEADER_FONT = Font(bold=True, color="FFFFFF")
TOTAL_FILL = PatternFill("solid", fgColor="E6F4F1")
THIN = Side(style="thin", color="B7D4CE")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _sheet(wb, title, headers, widths):
    ws = wb.create_sheet(title)
    ws.append(headers)
    for i, h in enumerate(headers, start=1):
        c = ws.cell(row=1, column=i)
        c.fill, c.font, c.border = HEADER_FILL, HEADER_FONT, BORDER
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = widths[i - 1] if i - 1 < len(widths) else 14
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "A2"
    return ws


def _finish(ws, n_rows, totals: dict[int, str] | None = None, label_col: int = 1):
    last = n_rows + 1
    ncols = ws.max_column
    ws.auto_filter.ref = f"A1:{get_column_letter(ncols)}{max(last, 1)}"
    for row in ws.iter_rows(min_row=2, max_row=last):
        for c in row:
            c.border = BORDER
            c.alignment = Alignment(vertical="top", wrap_text=isinstance(c.value, str) and len(c.value) > 40)
    if totals and n_rows:
        tr = last + 1
        ws.cell(row=tr, column=label_col, value="TOTAL / AVERAGE").font = Font(bold=True)
        for col, func in totals.items():
            L = get_column_letter(col)
            ws.cell(row=tr, column=col, value=f"={func}({L}2:{L}{last})")
        for col in range(1, ncols + 1):
            c = ws.cell(row=tr, column=col)
            c.fill, c.border = TOTAL_FILL, BORDER
            c.font = Font(bold=True)


def _fmt(dt):
    return dt.replace(tzinfo=None) if dt else None


def build_workbook(sessions) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)

    # 1. Candidate Summary
    ws = _sheet(wb, "Candidate Summary",
                ["Candidate", "Email", "Session ID", "Challenge", "Language", "Status", "Started", "Completed",
                 "Duration (min)", "AI Prompts", "Test Runs", "Tokens Used", "Token Budget", "Budget Used %",
                 "Final Score (/100)", "Synthetic Seed Data"],
                [22, 28, 10, 34, 11, 12, 19, 19, 12, 10, 10, 12, 12, 12, 14, 12])
    for s in sessions:
        dur = None
        if s.started_at and s.completed_at:
            dur = round((s.completed_at - s.started_at).total_seconds() / 60, 1)
        ws.append([
            s.candidate.full_name, s.candidate.email, s.id, s.challenge.title, s.language, s.status,
            _fmt(s.started_at), _fmt(s.completed_at), dur, len(s.prompts), len(s.test_runs), s.tokens_used,
            s.token_budget, (s.tokens_used / s.token_budget) if s.token_budget else 0,
            s.score.total if s.score else None, "Yes" if s.is_synthetic else "No",
        ])
    for r in range(2, len(sessions) + 2):
        ws.cell(row=r, column=7).number_format = ws.cell(row=r, column=8).number_format = "yyyy-mm-dd hh:mm"
        ws.cell(row=r, column=14).number_format = "0.0%"
    _finish(ws, len(sessions), {10: "SUM", 11: "SUM", 12: "SUM", 13: "SUM", 15: "AVERAGE"})
    if sessions:
        ws.conditional_formatting.add(
            f"O2:O{len(sessions) + 1}",
            ColorScaleRule(start_type="num", start_value=0, start_color="F8696B",
                           mid_type="num", mid_value=50, mid_color="FFEB84",
                           end_type="num", end_value=100, end_color="63BE7B"))

    # 2. Score Breakdown
    ws = _sheet(wb, "Score Breakdown",
                ["Candidate", "Session ID", "Problem Understanding (/10)", "I/O Requirements (/10)",
                 "Edge Cases (/10)", "Constraints (/10)", "Prompt Quality (/40)", "Effective Refinement (/5)",
                 "Efficient Refinement (/5)", "Prompt Improvement (/10)", "Tests Passed", "Tests Total",
                 "Test Cases (/30)", "Bug Identification (/10)", "Debug Fix (/10)", "Debugging (/20)",
                 "Total (/100)", "Calculation"],
                [22, 10, 14, 12, 11, 12, 12, 12, 12, 12, 10, 10, 11, 13, 11, 11, 11, 50])
    n = 0
    for s in sessions:
        if not s.score:
            continue
        b = s.score.breakdown or {}
        crit = (b.get("prompt_quality") or {}).get("criteria") or {}
        pi = b.get("prompt_improvement") or {}
        tc = b.get("test_cases") or {}
        dbg = b.get("debugging") or {}
        n += 1
        r = n + 1
        ws.append([
            s.candidate.full_name, s.id,
            (crit.get("problem_understanding") or {}).get("points", 0),
            (crit.get("io_requirements") or {}).get("points", 0),
            (crit.get("edge_cases") or {}).get("points", 0),
            (crit.get("constraints") or {}).get("points", 0),
            f"=SUM(C{r}:F{r})",
            (pi.get("effective_refinement") or {}).get("points", 0),
            (pi.get("efficient_refinement") or {}).get("points", 0),
            f"=H{r}+I{r}",
            tc.get("passed", 0), tc.get("total", 0),
            tc.get("points", 0),
            (dbg.get("identification") or {}).get("points", 0),
            (dbg.get("fix") or {}).get("points", 0),
            f"=N{r}+O{r}",
            f"=G{r}+J{r}+M{r}+P{r}",
            b.get("formula", ""),
        ])
    _finish(ws, n, {c: "AVERAGE" for c in range(3, 18)})

    # 3. Token Analytics
    ws = _sheet(wb, "Token Analytics",
                ["Candidate", "Candidate ID", "Session ID", "Request #", "Timestamp", "Input Tokens",
                 "Output Tokens", "Total Tokens", "Cached Input Tokens", "Cumulative", "Token Budget",
                 "Remaining", "Usage Source", "Estimated?", "Est. Tokens Saved by Optimization"],
                [22, 11, 10, 9, 19, 11, 11, 11, 12, 11, 11, 11, 15, 10, 16])
    n = 0
    for s in sessions:
        for t in s.token_usage:
            n += 1
            ws.append([
                s.candidate.full_name, s.candidate_id, s.id, t.request_number, _fmt(t.created_at),
                t.input_tokens, t.output_tokens, t.total_tokens, t.cached_input_tokens, t.cumulative_tokens,
                t.token_budget, t.remaining_tokens, t.usage_source, "Yes" if t.is_estimated else "No (actual)",
                int((t.optimization or {}).get("estimated_tokens_saved", 0)),
            ])
            ws.cell(row=n + 1, column=5).number_format = "yyyy-mm-dd hh:mm:ss"
    _finish(ws, n, {6: "SUM", 7: "SUM", 8: "SUM", 9: "SUM", 15: "SUM"})

    # 4. Prompt History
    ws = _sheet(wb, "Prompt History",
                ["Candidate", "Session ID", "Request #", "Timestamp", "Prompt", "AI Mode", "Served From Cache",
                 "Prompt Quality (/40)", "Generated Code Lines"],
                [22, 10, 9, 19, 70, 10, 10, 12, 12])
    n = 0
    for s in sessions:
        for p in s.prompts:
            n += 1
            ws.append([
                s.candidate.full_name, s.id, p.request_number, _fmt(p.created_at), p.prompt_text, p.ai_mode,
                "Yes" if p.is_cached else "No", score_prompt(p.prompt_text, s.challenge.rubric or {})["total"],
                len((p.generated_code or "").splitlines()),
            ])
            ws.cell(row=n + 1, column=4).number_format = "yyyy-mm-dd hh:mm:ss"
    _finish(ws, n, {8: "AVERAGE", 9: "SUM"})

    # 5. Test Results
    ws = _sheet(wb, "Test Results",
                ["Candidate", "Session ID", "Run #", "Stage", "Timestamp", "Public Passed", "Public Total",
                 "Hidden Passed", "Hidden Total", "Debug Passed", "Debug Total", "Passed", "Total", "Pass Rate",
                 "Execution Mode", "Duration (ms)"],
                [22, 10, 7, 11, 19, 10, 10, 10, 10, 10, 10, 9, 9, 10, 16, 11])
    n = 0
    for s in sessions:
        for r in s.test_runs:
            n += 1
            row = n + 1
            ws.append([
                s.candidate.full_name, s.id, r.run_number, r.stage, _fmt(r.created_at), r.public_passed,
                r.public_total, r.hidden_passed, r.hidden_total, r.debug_passed, r.debug_total, r.passed, r.total,
                f"=IF(M{row}=0,0,L{row}/M{row})", r.execution_mode, r.duration_ms,
            ])
            ws.cell(row=row, column=5).number_format = "yyyy-mm-dd hh:mm:ss"
            ws.cell(row=row, column=14).number_format = "0%"
    _finish(ws, n, {6: "SUM", 7: "SUM", 8: "SUM", 9: "SUM", 10: "SUM", 11: "SUM", 12: "SUM", 13: "SUM"})
    if n:
        ws.cell(row=n + 2, column=14, value=f"=IF(M{n + 2}=0,0,L{n + 2}/M{n + 2})").number_format = "0%"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
