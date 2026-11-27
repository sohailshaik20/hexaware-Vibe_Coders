import { STATUS_COLORS, fmtNum } from "../utils/format";

const LABEL = { ok: "Within budget", warning: "Warning - over 70%", high: "High consumption - over 90%", exhausted: "Budget exhausted" };

export default function TokenMeter({ tokens, compact, onClick }) {
  if (!tokens) return null;
  const pct = Math.min(100, tokens.percent_used || 0);
  const color = STATUS_COLORS[tokens.warning_level] || STATUS_COLORS.ok;
  const body = (
    <>
      <div className="row between small" style={{ marginBottom: 4 }}>
        <span>{compact ? "Tokens" : "Token budget"} {fmtNum(tokens.tokens_used)} / {fmtNum(tokens.token_budget)}</span>
        <strong style={{ color }}>{pct.toFixed(0)}%</strong>
      </div>
      <div className="meter" role="progressbar" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100} aria-label="Token budget used">
        <span style={{ width: `${pct}%`, background: color }} />
      </div>
      {!compact && <div className="small" style={{ color, marginTop: 4, fontWeight: 600 }}>{LABEL[tokens.warning_level]}</div>}
    </>
  );
  if (onClick) {
    return <button className="mini-meter" onClick={onClick} title="Open token dashboard" style={{ background: "none", border: "none", color: "inherit", cursor: "pointer", textAlign: "left", padding: 0 }}>{body}</button>;
  }
  return <div className={compact ? "mini-meter" : ""}>{body}</div>;
}
