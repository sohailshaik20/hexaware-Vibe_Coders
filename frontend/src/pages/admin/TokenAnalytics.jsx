import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api, { errorMessage } from "../../api/client";
import { useTheme } from "../../context/ThemeContext";
import { Alert, Loading, StatCard } from "../../components/ui";
import { fmtNum, fmtScore } from "../../utils/format";

const LEVEL = { ok: "", warning: "warn", high: "high", exhausted: "bad" };

export default function TokenAnalytics() {
  const { chart } = useTheme();
  const SERIES = chart.series;
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.get("/api/admin/token-analytics").then((r) => setD(r.data)).catch((e) => setError(errorMessage(e))); }, []);
  if (error) return <div className="page"><Alert>{error}</Alert></div>;
  if (!d) return <Loading />;
  const data = d.per_session.map((s) => ({ name: s.candidate_name.split(" ")[0] + ` #${s.session_id}`, Input: s.input_tokens, Output: s.output_tokens, budget: s.token_budget }));
  return (
    <div className="page">
      <div className="page-head"><div><h1>Token analytics</h1><p>AI token consumption per candidate and session. Mock and synthetic counts are estimates; Azure counts are actual.</p></div></div>
      <div className="grid cols-4">
        <StatCard label="Total tokens" value={fmtNum(d.total_tokens)} hint={`${fmtNum(d.total_input_tokens)} in / ${fmtNum(d.total_output_tokens)} out`} />
        <StatCard label="AI calls" value={fmtNum(d.total_ai_calls)} hint={`${d.total_cache_hits} served from cache`} />
        <StatCard label="Avg tokens / call" value={fmtNum(d.avg_tokens_per_call)} />
        <StatCard label="Est. tokens saved" value={fmtNum(d.estimated_tokens_saved)} hint="by context optimisation" />
      </div>
      <div className="card">
        <div className="card-title"><h3>Tokens per session</h3>
          <div className="legend"><span><i style={{ background: SERIES[0] }} />Input</span><span><i style={{ background: SERIES[1] }} />Output</span></div></div>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={data} margin={{ left: -6 }}>
            <CartesianGrid stroke={chart.grid} vertical={false} />
            <XAxis dataKey="name" tick={{ fontSize: 12, fill: chart.tick }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fontSize: 12, fill: chart.tick }} axisLine={false} tickLine={false} />
            <Tooltip cursor={{ fill: chart.cursor }} contentStyle={chart.tooltip} />
            <Bar isAnimationActive={false} dataKey="Input" stackId="a" fill={SERIES[0]} stroke={chart.tooltip.background} strokeWidth={2} maxBarSize={44} />
            <Bar isAnimationActive={false} dataKey="Output" stackId="a" fill={SERIES[1]} stroke={chart.tooltip.background} strokeWidth={2} radius={[4, 4, 0, 0]} maxBarSize={44} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="card table-wrap">
        <table>
          <thead><tr><th>Candidate</th><th>Challenge</th><th className="num">Used / budget</th><th className="num">% used</th><th>Level</th><th className="num">AI calls</th><th className="num">Cache hits</th><th className="num">Avg / call</th><th>Count type</th><th className="num">Score</th><th></th></tr></thead>
          <tbody>{d.per_session.map((s) => (
            <tr key={s.session_id}>
              <td><strong>{s.candidate_name}</strong></td><td>{s.challenge_title}</td>
              <td className="num">{fmtNum(s.tokens_used)} / {fmtNum(s.token_budget)}</td><td className="num">{s.percent_used}%</td>
              <td><span className={`badge ${LEVEL[s.warning_level]}`}>{s.warning_level}</span></td>
              <td className="num">{s.ai_calls}</td><td className="num">{s.cache_hits}</td><td className="num">{fmtNum(s.avg_tokens_per_call)}</td>
              <td className="small">{s.usage_sources.join(", ")}</td><td className="num">{fmtScore(s.score)}</td>
              <td><Link to={`/admin/results/${s.session_id}`}>Details</Link></td>
            </tr>
          ))}</tbody>
        </table>
      </div>
    </div>
  );
}
