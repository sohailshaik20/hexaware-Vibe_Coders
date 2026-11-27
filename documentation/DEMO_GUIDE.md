# Demo Guide: showing every major feature

Prerequisite: the database, backend and frontend are running (see INSTALLATION_GUIDE.md).
Without Azure credentials the AI runs in **MOCK AI** mode, which is clearly labelled in the UI.

---

## Part A. Administrator tour (about 5 minutes)

Log in as **admin@promptforge.dev / Forge@Admin1**. Use the **Light / Dark** button in the top bar to switch themes at any time.

1. **Dashboard**: candidates, sessions, average score, tokens consumed, score distribution and sessions by status.
   The badges at the top right show the **AI mode** (Mock / Azure) and **execution mode** (Docker sandbox).
2. **Results**: the 5 synthetic candidates (flagged *synthetic*) with the 4 score components and total.
   Filter by challenge or status.
   * Open **Omar Siddiqui → Details** (he repeated near-identical prompts and never reached debugging):
     * *Score breakdown*: each number has its calculation (e.g. near-duplicate prompts reduced efficient refinement).
     * *Prompts*: every prompt with its per-criterion prompt score and the AI response.
     * *Test runs*: admins see hidden test inputs, expected output and actual output.
     * *Debugging*: the injected bug (operator, line, original → mutated snippet), the candidate's explanation, and whether the location was found and the bug fixed.
     * *Tokens*: a 93 % **high-consumption warning**, per-request input/output chart, cumulative trend vs budget with the 70 % line, and a request log showing the optimisation applied to each request.
     * *Code revisions* and *Audit log*.
   * Click **Recalculate score** to re-run the scoring engine.
3. **Challenges → Second-Largest Unique Number**
   * *Details*: statement, formats, constraints, examples, languages, time limit, token budget.
   * *Test cases*: public / hidden / debug tests. Add, edit or remove, then **Save challenge**.
   * *Solutions & bug*: starter, reference and mock-naive code per language, plus the bug configuration.
   * *Scoring rubric*: keyword aspects per criterion and refinement thresholds.
   * Click **Validate reference solution**: the reference runs against all tests in the Docker sandbox (expect 15/15 for Python and JavaScript).
4. **Candidates**: create a candidate, then **Assign challenge** to them (pick challenge + language). Deactivate or reactivate accounts.
5. **Token Analytics**: totals, tokens per session (input vs output), and a per-session table with warning levels and count type (estimated / actual).
6. **Leaderboard**: finished sessions ranked with a stacked bar of the 4 score components. Filter by challenge or rank by a single component. Ties go to the candidate who used fewer tokens.
7. **Audit Trail**: logins, AI requests, test runs, bug injections, exports and so on.
8. **Download Excel** (top bar): a workbook with *Candidate Summary, Score Breakdown, Token Analytics, Prompt History, Test Results*. It has filters, frozen headers, formatting and calculated totals. A copy is also saved in the `reports/` folder.

## Part B. Candidate workflow (about 5 minutes)

Sign out, then log in as **candidate@promptforge.dev / Forge@2026**.

1. Open **Second-Largest Unique Number → Open → Start assessment**. The timer starts.
2. **A weak prompt first.** In the **Forge Assistant** panel type:
   `Write code to find the second largest number in the list` and click **Generate code**.
   The code appears in the editor. The message shows its token cost and an *estimated (mock)* badge.
3. Click **Run tests**. Several tests fail: duplicates, empty list and so on. Click a failed **public** test to see
   input / expected / your output / stderr. **Hidden** tests only show pass/fail.
4. **Refine.** Tick *Include my current code* and write a complete prompt, e.g.:
   `Read n then n integers from stdin. Print the second largest distinct (unique) value; handle duplicates, empty list, single element and negative numbers; print NONE if it does not exist. n up to 10^5, values up to 10^9, efficient.`
   Click **Refine & regenerate**. Send the *same* prompt again to see a **cache hit** (0 tokens).
5. Click **Run tests**. All 9 pass, so the **debugging stage** starts:
   * the orange banner says a bug was injected into your code,
   * the stage indicator switches to *2 Debugging*,
   * the AI assistant is disabled, and earlier code is hidden in History.
6. Find the bug. For this challenge it is usually the removed de-duplication: `sorted(nums, ...)` instead of
   `sorted(set(nums), ...)`. Fix it in the editor. "Run public tests" is a practice run and isn't scored.
7. Write an explanation, e.g. `The set() de-duplication was removed so duplicates were counted twice`, and click **Submit fix**.
8. Open **Tokens**: budget, consumed, remaining, %, per-request chart, trend chart, suggestions and the request log.
9. Open **History**: every prompt and code revision.
10. Click **Finish → Finish and see my score**. You get the explained breakdown, e.g. `40 + 9.5 + 30 + 20 = 99.5` (the repeated identical prompt from step 4 cost 0.5 efficiency points).

Then log back in as admin. The new session appears in Results, Token Analytics, the Leaderboard, the Audit Trail and the Excel export.

## Part C. Other scenarios to try

* **Token budget limits**: edit a challenge's token budget to e.g. 1000, assign it, and send long prompts with code
  included. You'll see the 70 % and 90 % warnings, then requests blocked at 100 %.
* **JavaScript**: the demo candidate's *Merge Overlapping Intervals* assessment uses JavaScript. *Longest Consecutive Run* is assigned in Python.
* **Expiry**: set a 5-minute time limit, start, and wait. The session becomes *Expired* and is scored automatically.
* **Azure**: add credentials to `.env` and restart the backend. Badges switch to *Azure OpenAI GPT-4o* and token counts to *actual (Azure)*.
