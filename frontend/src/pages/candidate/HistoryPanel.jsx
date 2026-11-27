import { useState } from "react";
import { Tabs } from "../../components/ui";
import { fmtDate } from "../../utils/format";

const SOURCE = { ai_generated: "AI generated", candidate_edit: "Your edit", test_run: "Test run", bug_injected: "Bug injected", debug_submission: "Debug submission" };

export default function HistoryPanel({ history, onLoad }) {
  const [tab, setTab] = useState("prompts");
  return (
    <div>
      <Tabs active={tab} onChange={setTab} tabs={[["prompts", `Prompts (${history.prompts.length})`], ["revisions", `Code revisions (${history.revisions.length})`]]} />
      {history.code_hidden_reason && <div className="alert info small" style={{ marginBottom: 10 }}>Code from the coding stage is hidden during the debugging stage.</div>}
      <div className="drawer-list">
        {tab === "prompts" && (history.prompts.length === 0 ? <div className="empty">No prompts yet.</div> :
          history.prompts.map((p) => (
            <div key={p.request_number} className="item">
              <div className="row between small"><strong>Request #{p.request_number}</strong>
                <span className="row">{p.cached && <span className="badge info">cached</span>}<span className="badge">{p.ai_mode}</span><span className="subtle">{fmtDate(p.created_at)}</span></span></div>
              <pre>{p.prompt}</pre>
              {p.generated_code && <button className="btn sm" onClick={() => onLoad(p.generated_code)}>Load generated code</button>}
            </div>
          )))}
        {tab === "revisions" && history.revisions.slice().reverse().map((r) => (
          <div key={r.revision_number} className="item">
            <div className="row between small"><strong>Revision {r.revision_number}</strong>
              <span className="row"><span className="badge">{SOURCE[r.source] || r.source}</span><span className="badge">{r.stage}</span><span className="subtle">{r.lines} lines, {fmtDate(r.created_at)}</span></span></div>
            {r.code ? (
              <details><summary className="small">Show code</summary><pre>{r.code}</pre><button className="btn sm" onClick={() => onLoad(r.code)}>Load into editor</button></details>
            ) : <div className="small subtle">Code hidden during debugging</div>}
          </div>
        ))}
      </div>
    </div>
  );
}
