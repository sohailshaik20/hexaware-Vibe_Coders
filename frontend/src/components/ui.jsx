import { STATUS_LABEL } from "../utils/format";

export function Spinner({ large }) {
  return <span className={`spinner${large ? " lg" : ""}`} role="status" aria-label="Loading" />;
}

export function Loading({ text = "Loading..." }) {
  return <div className="center-pad"><Spinner large /> {text}</div>;
}

export function Alert({ type = "error", children, onClose }) {
  if (!children) return null;
  return (
    <div className={`alert ${type}`} role={type === "error" ? "alert" : "status"}>
      <div>{children}</div>
      {onClose && <button className="close" onClick={onClose} aria-label="Dismiss">x</button>}
    </div>
  );
}

export function StatCard({ label, value, hint, tone }) {
  return (
    <div className="card stat">
      <span className="label">{label}</span>
      <span className="value" style={tone ? { color: tone } : undefined}>{value}</span>
      {hint && <span className="hint">{hint}</span>}
    </div>
  );
}

const STATUS_TONE = { assigned: "", in_progress: "info", debugging: "high", completed: "good", expired: "bad" };
export function StatusBadge({ status }) {
  return <span className={`badge ${STATUS_TONE[status] || ""}`}>{STATUS_LABEL[status] || status}</span>;
}

export function Modal({ title, onClose, children, narrow }) {
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className={`modal${narrow ? " narrow" : ""}`} role="dialog" aria-label={title}>
        <div className="modal-head">
          <h3 style={{ margin: 0 }}>{title}</h3>
          <button className="btn ghost sm" onClick={onClose} aria-label="Close">Close</button>
        </div>
        <div className="modal-body">{children}</div>
      </div>
    </div>
  );
}

export function Tabs({ tabs, active, onChange }) {
  return (
    <div className="tabs" role="tablist">
      {tabs.map(([key, label]) => (
        <button key={key} role="tab" aria-selected={active === key} className={`tab${active === key ? " active" : ""}`} onClick={() => onChange(key)}>
          {label}
        </button>
      ))}
    </div>
  );
}

export function UsageBadge({ source, estimated }) {
  if (source === "cache_hit") return <span className="badge info">cache hit - 0 tokens</span>;
  if (source === "azure_actual") return <span className="badge good">actual (Azure)</span>;
  if (source === "seed_synthetic") return <span className="badge">synthetic estimate</span>;
  return <span className="badge mock">{estimated ? "estimated (mock)" : source}</span>;
}
