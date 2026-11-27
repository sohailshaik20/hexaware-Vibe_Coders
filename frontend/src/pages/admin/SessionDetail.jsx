import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api, { errorMessage } from "../../api/client";
import ScoreBreakdown from "../../components/ScoreBreakdown";
import { PerRequestChart, RequestTable, TrendChart } from "../../components/TokenCharts";
import TokenMeter from "../../components/TokenMeter";
import { Alert, Loading, Spinner, StatusBadge, Tabs } from "../../components/ui";
import { fmtDate } from "../../utils/format";

export default function SessionDetail() {
  const { id } = useParams();
  const [d, setD] = useState(null);
  const [tab, setTab] = useState("score");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const load = () => api.get(`/api/admin/sessions/${id}`).then((r) => setD(r.data)).catch((e) => setError(errorMessage(e)));
  useEffect(() => { load(); }, [id]);

  async function recalc() {
    setBusy(true);
    try { await api.post(`/api/admin/sessions/${id}/recalculate`); await load(); } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); }
  }

  if (error && !d) return <div className="page"><Alert>{error}</Alert></div>;
  if (!d) return <Loading />;
  const bug = d.bug_injection;

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <Link to="/admin/results" className="small">&larr; All results</Link>
          <h1>{d.candidate_name} - {d.challenge_title}</h1>
          <div className="row wrap small muted">
            <StatusBadge status={d.status} /> <span>{d.language}</span> <span>Started {fmtDate(d.started_at)}</span>
            <span>Completed {fmtDate(d.completed_at)}</span> {d.is_synthetic && <span className="badge">synthetic seed data</span>}
          </div>
        </div>
        <button className="btn" onClick={recalc} disabled={busy || d.status === "assigned"}>{busy && <Spinner />} Recalculate score</button>
      </div>
      <Alert onClose={() => setError("")}>{error}</Alert>
      <div className="card">
        <Tabs active={tab} onChange={setTab} tabs={[["score", "Score breakdown"], ["prompts", `Prompts (${d.prompts.length})`], ["runs", `Test runs (${d.test_runs.length})`], ["debug", "Debugging"], ["tokens", "Tokens"], ["revisions", `Code revisions (${d.revisions.length})`], ["audit", "Audit log"]]} />
        {tab === "score" && <ScoreBreakdown score={d.score_breakdown} />}
        {tab === "prompts" && (
          <div className="stack">
            {d.prompts.length === 0 && <div className="empty">No prompts.</div>}
            {d.prompts.map((p) => (
              <div key={p.request_number} className="score-cat">
                <div className="head"><span>Request #{p.request_number} <span className={`badge ${p.ai_mode === "azure" ? "good" : p.ai_mode === "cache" ? "info" : "mock"}`}>{p.ai_mode}</span></span>
                  <span>Prompt score {p.prompt_score.total} / 40</span></div>
                <pre>{p.prompt}</pre>
                <div className="small muted">
                  {Object.values(p.prompt_score.criteria).map((c) => `${c.label}: ${c.points}`).join(" | ")}
                </div>
                <details><summary className="small">AI response</summary><pre>{p.response}</pre></details>
              </div>
            ))}
          </div>
        )}
        {tab === "runs" && (
          <div className="stack">
            {d.test_runs.map((r) => (
              <div key={r.run_number} className="score-cat">
                <div className="head"><span>Run #{r.run_number} <span className="badge">{r.stage}</span> <span className="subtle small">{r.execution_mode}</span></span>
                  <span>{r.passed}/{r.total} passed</span></div>
                <table><thead><tr><th>Kind</th><th>Test</th><th>Status</th><th>Input</th><th>Expected</th><th>Actual</th></tr></thead>
                  <tbody>{r.results.map((t, i) => (
                    <tr key={i}><td><span className="badge">{t.kind}</span></td><td>{t.name}</td>
                      <td><span className={`badge ${t.passed ? "good" : "bad"}`}>{t.status}</span></td>
                      <td className="mono small">{(t.input || "").slice(0, 60)}</td><td className="mono small">{t.expected}</td>
                      <td className="mono small">{t.actual}{t.stderr && <div className="subtle">{t.stderr.slice(-160)}</div>}</td></tr>
                  ))}</tbody></table>
              </div>
            ))}
            {d.test_runs.length === 0 && <div className="empty">Tests were never run.</div>}
          </div>
        )}
        {tab === "debug" && (bug ? (
          <div className="stack">
            <dl className="kv">
              <dt>Operator</dt><dd><code>{bug.operator}</code> ({bug.strategy}, seed {bug.seed})</dd>
              <dt>Line</dt><dd>{bug.line_number}</dd>
              <dt>Change</dt><dd><code>{bug.original_snippet}</code> &rarr; <code>{bug.mutated_snippet}</code></dd>
              <dt>Candidate explanation</dt><dd>{bug.candidate_explanation || <span className="subtle">none</span>}</dd>
              <dt>Location identified</dt><dd>{bug.location_identified ? "Yes" : "No"}</dd>
              <dt>Explanation matched</dt><dd>{bug.explanation_matched ? "Yes" : "No"}</dd>
              <dt>Fixed</dt><dd>{bug.fixed ? "Yes - all debug tests pass" : "No"}</dd>
            </dl>
            <div><label>Buggy code given to the candidate</label><pre>{bug.buggy_code}</pre></div>
          </div>
        ) : <div className="empty">The debugging stage was not reached.</div>)}
        {tab === "tokens" && (
          <div className="stack">
            <TokenMeter tokens={d.tokens} />
            {d.tokens.any_estimated && <Alert type="info">Some token counts are estimates (mock AI or synthetic seed data). Azure requests record the actual usage returned by the API.</Alert>}
            <div className="grid cols-2"><PerRequestChart perRequest={d.tokens.per_request} /><TrendChart perRequest={d.tokens.per_request} budget={d.tokens.token_budget} /></div>
            <RequestTable perRequest={d.tokens.per_request} />
          </div>
        )}
        {tab === "revisions" && (
          <div className="stack">{d.revisions.map((r) => (
            <details key={r.revision_number} className="score-cat"><summary>Revision {r.revision_number} - <span className="badge">{r.source}</span> <span className="small subtle">{r.stage}, {fmtDate(r.created_at)}</span></summary><pre>{r.code}</pre></details>
          ))}</div>
        )}
        {tab === "audit" && (
          <table><thead><tr><th>Time</th><th>Action</th><th>Details</th></tr></thead>
            <tbody>{d.audit_log.map((a, i) => <tr key={i}><td className="small">{fmtDate(a.created_at)}</td><td><span className="badge">{a.action}</span></td><td className="mono small">{JSON.stringify(a.details)}</td></tr>)}</tbody></table>
        )}
      </div>
    </div>
  );
}
