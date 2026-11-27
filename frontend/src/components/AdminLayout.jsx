import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { downloadExcel, errorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { ThemeToggle } from "../context/ThemeContext";
import { Alert, Spinner } from "./ui";

const NAV = [
  ["/admin", "Dashboard", true],
  ["/admin/challenges", "Challenges"],
  ["/admin/candidates", "Candidates"],
  ["/admin/results", "Results"],
  ["/admin/leaderboard", "Leaderboard"],
  ["/admin/tokens", "Token Analytics"],
  ["/admin/audit", "Audit Trail"],
];

export function Brand() {
  return (
    <div className="brand">
      <span className="brand-mark">VC</span>
      <span>VIBE CODERS <br /><small>Vibe with AI</small></span>
    </div>
  );
}

export default function AdminLayout() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);

  async function exportExcel() {
    setBusy(true);
    setMsg(null);
    try {
      const name = await downloadExcel();
      setMsg({ type: "success", text: `Downloaded ${name}` });
    } catch (e) {
      setMsg({ type: "error", text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <header className="topnav">
        <div className="topnav-inner">
          <Brand />
          <nav className="navlinks grow" aria-label="Admin navigation">
            {NAV.map(([to, label, end]) => (
              <NavLink key={to} to={to} end={end} className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}>{label}</NavLink>
            ))}
          </nav>
          <div className="row">
            <button className="btn accent sm" onClick={exportExcel} disabled={busy}>{busy && <Spinner />} Download Excel</button>
            <ThemeToggle />
            <span className="small muted" title={user?.email}>{user?.full_name}</span>
            <button className="btn sm" onClick={() => { logout(); nav("/login"); }}>Sign out</button>
          </div>
        </div>
      </header>
      {msg && <div className="page" style={{ paddingBottom: 0 }}><Alert type={msg.type} onClose={() => setMsg(null)}>{msg.text}</Alert></div>}
      <Outlet />
    </div>
  );
}
