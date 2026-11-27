import { useState } from "react";
import { Tabs } from "../../components/ui";

export default function ProblemPanel({ challenge: c }) {
  const [tab, setTab] = useState("problem");
  return (
    <div className="panel problem-panel">
      <div className="panel-head"><span>Challenge</span><span className="badge">{c.difficulty}</span></div>
      <div className="panel-body problem">
        <Tabs active={tab} onChange={setTab} tabs={[["problem", "Problem"], ["tests", `Public tests (${c.public_tests.length})`]]} />
        {tab === "problem" ? (
          <>
            <h2>{c.title}</h2>
            <div style={{ whiteSpace: "pre-wrap" }}>{c.description.replace(/\*\*/g, "").replace(/`/g, "")}</div>
            <div className="section"><h4>Input format</h4><div style={{ whiteSpace: "pre-wrap" }}>{c.input_format}</div></div>
            <div className="section"><h4>Output format</h4><div style={{ whiteSpace: "pre-wrap" }}>{c.output_format}</div></div>
            <div className="section"><h4>Constraints</h4><div style={{ whiteSpace: "pre-wrap" }}>{c.constraints}</div></div>
            <div className="section"><h4>Examples</h4>
              {c.examples.map((e, i) => (
                <div key={i} style={{ marginBottom: 10 }}>
                  <div className="small muted">Input</div><pre>{e.input}</pre>
                  <div className="small muted">Output</div><pre>{e.output}</pre>
                  {e.explanation && <div className="small muted">{e.explanation}</div>}
                </div>
              ))}
            </div>
            <div className="section small subtle">
              Plus {c.hidden_test_count} hidden tests (pass/fail only) and {c.debug_test_count} debugging-stage tests.
            </div>
          </>
        ) : (
          c.public_tests.map((t, i) => (
            <div key={i} style={{ marginBottom: 12 }}>
              <strong>{t.name}</strong>
              <div className="small muted">stdin</div><pre>{t.input || "(empty)"}</pre>
              <div className="small muted">expected stdout</div><pre>{t.expected || "(empty)"}</pre>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
