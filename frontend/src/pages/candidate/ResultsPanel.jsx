import { useState } from "react";
import { Spinner } from "../../components/ui";

const STATUS_TEXT = { passed: "Passed", wrong_answer: "Wrong answer", runtime_error: "Runtime error", time_limit_exceeded: "Time limit exceeded", not_run: "Not run" };

function Chip({ label, v }) {
  if (!v || !v.total) return null;
  const cls = v.passed === v.total ? "good" : v.passed === 0 ? "bad" : "warn";
  return <span className={`badge ${cls}`}>{label} {v.passed}/{v.total}</span>;
}

export default function ResultsPanel({ run, busy }) {
  const [open, setOpen] = useState(null);
  return (
    <div className="panel results-panel">
      <div className="panel-head">
        <span>Test results {run?.practice && <span className="badge">practice run - not scored</span>}</span>
        {run && (
          <div className="row">
            <Chip label="Public" v={run.public} /><Chip label="Hidden" v={run.hidden} /><Chip label="Debug" v={run.debug} />
            <span className="small subtle">{run.execution_mode === "docker" ? "isolated Docker sandbox" : run.execution_mode}</span>
          </div>
        )}
      </div>
      <div className="panel-body">
        {busy && <div className="row muted"><Spinner /> Running your code in the sandbox...</div>}
        {!busy && !run && <div className="empty small">Run your code to see results here.</div>}
        {!busy && run && (
          <>
            {run.execution_mode === "local-unsafe-dev" && <div className="alert warning small" style={{ marginBottom: 8 }}>Local development execution mode (not isolated).</div>}
            {run.results.map((r, i) => (
              <div key={i}>
                <div className={`test-row ${r.passed ? "passed" : "failed"}`} onClick={() => setOpen(open === i ? null : i)}>
                  <strong style={{ color: r.passed ? "var(--good)" : "var(--bad)", width: 16 }}>{r.passed ? "✓" : "✗"}</strong>
                  <span className="grow">{r.name}</span>
                  <span className="badge">{r.kind}</span>
                  <span className="small muted">{STATUS_TEXT[r.status] || r.status}</span>
                  <span className="small subtle">{r.time_ms} ms</span>
                </div>
                {open === i && (r.kind === "public" ? (
                  <div className="grid cols-3" style={{ gap: 8, marginBottom: 8 }}>
                    <div><div className="small muted">Input</div><pre>{r.input || "(empty)"}</pre></div>
                    <div><div className="small muted">Expected</div><pre>{r.expected || "(empty)"}</pre></div>
                    <div><div className="small muted">Your output</div><pre>{r.actual || "(empty)"}</pre></div>
                    {r.stderr && <div style={{ gridColumn: "1 / -1" }}><div className="small muted">Error output</div><pre>{r.stderr}</pre></div>}
                  </div>
                ) : <div className="small muted" style={{ margin: "0 0 8px 8px" }}>Hidden test: the input and expected output are not shown.</div>)}
              </div>
            ))}
          </>
        )}
      </div>
    </div>
  );
}
