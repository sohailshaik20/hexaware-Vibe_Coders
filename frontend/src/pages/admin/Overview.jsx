import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api, { errorMessage } from "../../api/client";
import { useTheme } from "../../context/ThemeContext";
import { Alert, Loading, StatCard, StatusBadge } from "../../components/ui";
import { STATUS_LABEL, fmtNum, fmtScore } from "../../utils/format";

export default function Overview() {
  const { chart } = useTheme();
  const SERIES = chart.series;
  const [data, setData] = useState(null);
  const [status, setStatus] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/api/admin/overview").then((r) => setData(r.data)).catch((e) => setError(errorMessage(e)));
    api.get("/api/system/status").then((r) => setStatus(r.data)).catch(() => {});
  }, []);

  if (error) return <div className="page"><Alert>{error}</Alert></div>;
  if (!data) return <Loading />;
  const statusData = Object.entries(data.sessions_by_status).map(([k, v]) => ({ status: STATUS_LABEL[k] || k, count: v }));

  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Dashboard overview</h1><p>Assessment activity across all candidates and challenges.</p></div>
        {status && (
          <div className="row wrap">
            <span className={`badge ${status.ai.mode === "azure" ? "good" : "mock"}`}>AI: {status.ai.label}</span>
            <span className={`badge ${status.execution.isolated ? "good" : "bad"}`}>
              Execution: {status.execution.isolated ? "Docker sandbox" : "LOCAL (unsafe, dev only)"}
            </span>
          </div>
        )}
      </div>
      <div className="grid cols-4">
        <StatCard label="Candidates" value={fmtNum(data.candidates)} hint={`${data.challenges} challenges`} />
        <StatCard label="Assessment sessions" value={fmtNum(data.sessions)} hint={`${data.sessions_by_status.completed || 0} completed`} />
        <StatCard label="Average score" value={data.average_score ?? "-"} hint={`Highest: ${fmtScore(data.highest_score)}`} />
        <StatCard label="Tokens consumed" value={fmtNum(data.total_tokens)} hint={`${fmtNum(data.ai_requests)} AI requests`} />
      </div>
      <div className="grid cols-2">
        <div className="card">
          <div className="card-title"><h3>Score distribution</h3><span className="small muted">completed + expired</span></div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data.score_distribution} margin={{ left: -20 }}>
              <CartesianGrid stroke={chart.grid} vertical={false} />
              <XAxis dataKey="range" tick={{ fontSize: 12, fill: chart.tick }} axisLine={false} tickLine={false} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: chart.tick }} axisLine={false} tickLine={false} />
              <Tooltip cursor={{ fill: chart.cursor }} contentStyle={chart.tooltip} />
              <Bar isAnimationActive={false} dataKey="count" name="Candidates" fill={SERIES[0]} radius={[4, 4, 0, 0]} maxBarSize={48} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <div className="card-title"><h3>Sessions by status</h3></div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={statusData} layout="vertical" margin={{ left: 20 }}>
              <CartesianGrid stroke={chart.grid} horizontal={false} />
              <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12, fill: chart.tick }} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey="status" tick={{ fontSize: 12, fill: chart.tick }} width={90} axisLine={false} tickLine={false} />
              <Tooltip cursor={{ fill: chart.cursor }} contentStyle={chart.tooltip} />
              <Bar isAnimationActive={false} dataKey="count" name="Sessions" fill={SERIES[0]} radius={[0, 4, 4, 0]} maxBarSize={26} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
      <div className="card">
        <div className="card-title"><h3>Recent sessions</h3><Link to="/admin/results">View all results</Link></div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Candidate</th><th>Challenge</th><th>Status</th><th className="num">Tokens</th><th className="num">Score</th><th></th></tr></thead>
            <tbody>
              {data.recent_sessions.map((s) => (
                <tr key={s.session_id}>
                  <td>{s.candidate_name} {s.is_synthetic && <span className="badge">synthetic</span>}</td>
                  <td>{s.challenge_title} <span className="subtle small">({s.language})</span></td>
                  <td><StatusBadge status={s.status} /></td>
                  <td className="num">{fmtNum(s.tokens_used)}</td>
                  <td className="num"><strong>{fmtScore(s.score?.total)}</strong></td>
                  <td><Link to={`/admin/results/${s.session_id}`}>Details</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
