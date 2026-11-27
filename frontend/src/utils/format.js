export const fmtNum = (n) => (n === null || n === undefined ? "-" : Number(n).toLocaleString());
export const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString() : "-");
export const fmtScore = (v) => (v === null || v === undefined ? "-" : Number(v).toFixed(v % 1 ? 1 : 0));
export function fmtDuration(seconds) {
  if (seconds === null || seconds === undefined) return "--:--";
  const s = Math.max(0, Math.floor(seconds));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  const pad = (x) => String(x).padStart(2, "0");
  return h ? `${h}:${pad(m)}:${pad(sec)}` : `${pad(m)}:${pad(sec)}`;
}
export const STATUS_LABEL = {
  assigned: "Not started",
  in_progress: "Coding",
  debugging: "Debugging",
  completed: "Completed",
  expired: "Expired",
};
// Status colours come from CSS variables so they follow the light/dark theme. Chart series colours: ThemeContext.
export const STATUS_COLORS = { ok: "var(--good)", warning: "var(--warn)", high: "var(--high)", exhausted: "var(--bad)" };
