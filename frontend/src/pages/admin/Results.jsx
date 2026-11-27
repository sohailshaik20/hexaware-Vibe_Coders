import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { downloadExcel, errorMessage } from "../../api/client";
import { Alert, Loading, Spinner, StatusBadge } from "../../components/ui";
import { fmtDate, fmtNum, fmtScore } from "../../utils/format";

export default function Results() {
  const [rows, setRows] = useState(null);
  const [challenges, setChallenges] = useState([]);
  const [filters, setFilters] = useState({ challenge_id: "", status: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => { api.get("/api/admin/challenges").then((r) => setChallenges(r.data)).catch(() => {}); }, []);
  useEffect(() => {
    setRows(null);
    const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v));
    api.get("/api/admin/sessions", { params }).then((r) => setRows(r.data)).catch((e) => setError(errorMessage(e)));
  }, [filters]);

  async function exportFiltered() {
    setBusy(true);
    try { await downloadExcel(filters.challenge_id || undefined); } catch (e) { setError(errorMessage(e)); } finally { setBusy(false); }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Assessment results</h1><p>Scores are calculated by the rule-based scoring engine. Open a session for the full explanation.</p></div>
        <button className="btn accent" onClick={exportFiltered} disabled={busy}>{busy && <Spinner />} Export {filters.challenge_id ? "this challenge" : "all"} to Excel</button>
      </div>
      <div className="row wrap">
        <select style={{ width: 260 }} value={filters.challenge_id} onChange={(e) => setFilters({ ...filters, challenge_id: e.target.value })} aria-label="Filter by challenge">
          <option value="">All challenges</option>
          {challenges.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
        </select>
        <select style={{ width: 180 }} value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })} aria-label="Filter by status">
          <option value="">All statuses</option>
          {["assigned", "in_progress", "debugging", "completed", "expired"].map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </div>
      <Alert onClose={() => setError("")}>{error}</Alert>
      {!rows ? <Loading /> : (
        <div className="card table-wrap">
          <table>
            <thead><tr>
              <th>Candidate</th><th>Challenge</th><th>Status</th><th>Completed</th>
              <th className="num">Prompt quality /40</th><th className="num">Improvement /10</th><th className="num">Tests /30</th><th className="num">Debug /20</th>
              <th className="num">Total</th><th className="num">Tokens</th><th></th>
            </tr></thead>
            <tbody>
              {rows.length === 0 && <tr><td colSpan={11} className="empty">No sessions match.</td></tr>}
              {rows.map((s) => (
                <tr key={s.session_id}>
                  <td><strong>{s.candidate_name}</strong> {s.is_synthetic && <span className="badge">synthetic</span>}<div className="small subtle">{s.candidate_email}</div></td>
                  <td>{s.challenge_title}<div className="small subtle">{s.language}</div></td>
                  <td><StatusBadge status={s.status} /></td>
                  <td className="small">{fmtDate(s.completed_at)}</td>
                  <td className="num">{fmtScore(s.score?.prompt_quality)}</td>
                  <td className="num">{fmtScore(s.score?.prompt_improvement)}</td>
                  <td className="num">{fmtScore(s.score?.test_cases)}</td>
                  <td className="num">{fmtScore(s.score?.debugging)}</td>
                  <td className="num"><strong>{fmtScore(s.score?.total)}</strong></td>
                  <td className="num">{fmtNum(s.tokens_used)} <span className="subtle small">/ {fmtNum(s.token_budget)}</span></td>
                  <td><Link to={`/admin/results/${s.session_id}`}>Details</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
