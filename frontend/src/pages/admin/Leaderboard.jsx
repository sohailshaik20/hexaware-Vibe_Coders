import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../../api/client";
import { Alert, Loading, StatusBadge } from "../../components/ui";
import { useTheme } from "../../context/ThemeContext";
import { fmtNum, fmtScore } from "../../utils/format";

const PARTS = [
  ["prompt_quality", "Prompt quality", 40],
  ["prompt_improvement", "Improvement", 10],
  ["test_cases", "Tests", 30],
  ["debugging", "Debugging", 20],
];

export default function Leaderboard() {
  const { chart } = useTheme();
  const [rows, setRows] = useState(null);
  const [challenges, setChallenges] = useState([]);
  const [challengeId, setChallengeId] = useState("");
  const [sortBy, setSortBy] = useState("total");
  const [error, setError] = useState("");

  useEffect(() => { api.get("/api/admin/challenges").then((r) => setChallenges(r.data)).catch(() => {}); }, []);
  useEffect(() => {
    setRows(null);
    api.get("/api/admin/sessions", { params: challengeId ? { challenge_id: challengeId } : {} })
      .then((r) => setRows(r.data)).catch((e) => setError(errorMessage(e)));
  }, [challengeId]);

  const ranked = useMemo(() => {
    const scored = (rows || []).filter((s) => s.score && ["completed", "expired"].includes(s.status));
    // ties: higher total first, then fewer tokens (more efficient), then earlier completion
    return scored.sort((a, b) =>
      (b.score[sortBy] - a.score[sortBy]) || (a.tokens_used - b.tokens_used) ||
      String(a.completed_at).localeCompare(String(b.completed_at)));
  }, [rows, sortBy]);

  return (
    <div className="page">
      <div className="page-head">
        <div><div className="eyebrow">Rankings</div><h1>Leaderboard</h1>
          <p>Finished assessments ranked by score. Ties go to the candidate who used fewer tokens.</p></div>
        <div className="row wrap">
          <select style={{ width: 260 }} value={challengeId} onChange={(e) => setChallengeId(e.target.value)} aria-label="Challenge">
            <option value="">All challenges</option>
            {challenges.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
          </select>
          <select style={{ width: 200 }} value={sortBy} onChange={(e) => setSortBy(e.target.value)} aria-label="Rank by">
            <option value="total">Rank by total</option>
            {PARTS.map(([k, label]) => <option key={k} value={k}>Rank by {label.toLowerCase()}</option>)}
          </select>
        </div>
      </div>
      <Alert onClose={() => setError("")}>{error}</Alert>
      {!rows ? <Loading /> : (
        <div className="card">
          <div className="legend" style={{ marginBottom: 10 }}>
            {PARTS.map(([k, label, max], i) => <span key={k}><i style={{ background: chart.series[i] }} />{label} (/{max})</span>)}
          </div>
          {ranked.length === 0 && <div className="empty">No finished assessments yet.</div>}
          {ranked.map((s, i) => (
            <div key={s.session_id} className="lb-row">
              <div className={`lb-rank${i < 3 ? ` r${i + 1}` : ""}`}>{i + 1}</div>
              <div>
                <Link to={`/admin/results/${s.session_id}`}><strong>{s.candidate_name}</strong></Link>
                <div className="small subtle">{s.challenge_title} | {s.language} | {fmtNum(s.tokens_used)} tokens</div>
                <div className="row" style={{ gap: 6, marginTop: 2 }}><StatusBadge status={s.status} />{s.is_synthetic && <span className="badge">synthetic</span>}</div>
              </div>
              <div>
                <div className="lb-bar" role="img" aria-label={PARTS.map(([k, label]) => `${label} ${s.score[k]}`).join(", ")}>
                  {PARTS.map(([k, label], j) => (
                    <span key={k} title={`${label}: ${fmtScore(s.score[k])}`} style={{ width: `${s.score[k]}%`, background: chart.series[j] }} />
                  ))}
                </div>
                <div className="small subtle" style={{ marginTop: 4 }}>
                  {PARTS.map(([k, label, max]) => `${label} ${fmtScore(s.score[k])}/${max}`).join("  ·  ")}
                </div>
              </div>
              <div className="lb-total">{fmtScore(s.score.total)}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
