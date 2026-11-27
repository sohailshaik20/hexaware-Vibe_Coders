import { useEffect, useState } from "react";
import api, { errorMessage } from "../../api/client";
import { PerRequestChart, RequestTable, TrendChart } from "../../components/TokenCharts";
import TokenMeter from "../../components/TokenMeter";
import { Alert, Loading, StatCard } from "../../components/ui";
import { STATUS_COLORS, fmtNum } from "../../utils/format";

export default function TokenDashboard({ sessionId, ai }) {
  const [t, setT] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const load = () => api.get(`/api/sessions/${sessionId}/tokens`).then((r) => setT(r.data)).catch((e) => setError(errorMessage(e)));
    load();
    const iv = setInterval(load, 5000); // live refresh
    return () => clearInterval(iv);
  }, [sessionId]);
  if (error) return <Alert>{error}</Alert>;
  if (!t) return <Loading />;
  const warn = { warning: "warning", high: "high", exhausted: "error" }[t.warning_level];
  return (
    <div className="stack">
      <div className="grid cols-4">
        <StatCard label="Total budget" value={fmtNum(t.token_budget)} />
        <StatCard label="Consumed" value={fmtNum(t.tokens_used)} hint={`${t.ai_calls} AI calls, ${t.cache_hits} cache hits`} />
        <StatCard label="Remaining" value={fmtNum(t.remaining_tokens)} />
        <StatCard label="Used" value={`${t.percent_used}%`} tone={STATUS_COLORS[t.warning_level]} hint={`~${fmtNum(t.estimated_tokens_saved)} tokens saved by optimisation`} />
      </div>
      <TokenMeter tokens={t} />
      {warn && <Alert type={warn}>{t.warning_message}</Alert>}
      <Alert type="info">
        {ai.mode === "azure" ? "Counts are the actual usage reported by Azure OpenAI." :
          "MOCK AI mode: no real model is called, so token counts are estimates (about 4 characters per token)."}
      </Alert>
      <div className="grid cols-2">
        <div className="card"><h4>Tokens per request</h4><PerRequestChart perRequest={t.per_request} /></div>
        <div className="card"><h4>Usage trend vs budget</h4><TrendChart perRequest={t.per_request} budget={t.token_budget} /></div>
      </div>
      <div className="card">
        <h4>Prompt-efficiency suggestions</h4>
        <ul style={{ margin: 0, paddingLeft: 18 }}>{t.suggestions.map((s, i) => <li key={i}>{s}</li>)}</ul>
      </div>
      <div className="card"><h4>Request log</h4><RequestTable perRequest={t.per_request} /></div>
    </div>
  );
}
