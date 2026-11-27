import { fmtScore } from "../utils/format";

function ringClass(total) {
  if (total >= 80) return "ring-good";
  if (total >= 60) return "ring-info";
  if (total >= 40) return "ring-warn";
  return "ring-bad";
}

function Sub({ label, points, max, explanation }) {
  return (
    <div className="sub-item">
      <div className="grow">
        <div>{label}</div>
        {explanation && <div className="expl">{explanation}</div>}
      </div>
      <strong style={{ whiteSpace: "nowrap" }}>{fmtScore(points)} / {max}</strong>
    </div>
  );
}

export default function ScoreBreakdown({ score }) {
  if (!score) return <div className="empty">No score calculated yet.</div>;
  const pq = score.prompt_quality || {};
  const pi = score.prompt_improvement || {};
  const tc = score.test_cases || {};
  const dbg = score.debugging || {};
  return (
    <div className="stack">
      <div className="score-hero">
        <div className={`score-ring ${ringClass(score.total)}`} aria-label={`Final score ${score.total} out of 100`}>{fmtScore(score.total)}</div>
        <div>
          <h3 style={{ marginBottom: 4 }}>Final score: {fmtScore(score.total)} / 100</h3>
          <div className="mono small muted">{score.formula}</div>
          <div className="small subtle">Rule-based and reproducible: every point below is explained.</div>
        </div>
      </div>
      <div className="grid cols-2">
        <div className="score-cat">
          <div className="head"><span>Prompt quality</span><span>{fmtScore(pq.points)} / 40</span></div>
          <div className="expl" style={{ marginBottom: 6 }}>{pq.explanation}</div>
          {Object.entries(pq.criteria || {}).map(([k, c]) => (
            <Sub key={k} label={c.label} points={c.points} max={c.max}
              explanation={`${c.explanation}${c.missing?.length ? ` - missing: ${c.missing.join(", ")}` : ""}`} />
          ))}
        </div>
        <div className="score-cat">
          <div className="head"><span>Prompt improvement</span><span>{fmtScore(pi.points)} / 10</span></div>
          {pi.effective_refinement && <Sub label="Effective refinement" {...pi.effective_refinement} />}
          {pi.efficient_refinement && <Sub label="Efficient refinement" {...pi.efficient_refinement} />}
        </div>
        <div className="score-cat">
          <div className="head"><span>Test cases</span><span>{fmtScore(tc.points)} / 30</span></div>
          <div className="expl">{tc.explanation}</div>
          {tc.public && <div className="small muted" style={{ marginTop: 4 }}>Public {tc.public} | Hidden {tc.hidden}</div>}
        </div>
        <div className="score-cat">
          <div className="head"><span>Debugging</span><span>{fmtScore(dbg.points)} / 20</span></div>
          {dbg.identification?.location ? (
            <>
              <Sub label="Bug location identified" {...dbg.identification.location} />
              <Sub label="Bug explained" {...dbg.identification.explanation} />
              <Sub label="Debug tests (fix)" {...dbg.fix} />
            </>
          ) : <div className="expl">{dbg.explanation}</div>}
        </div>
      </div>
    </div>
  );
}
