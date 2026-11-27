import { useEffect, useState } from "react";
import api, { errorMessage } from "../../api/client";
import { Alert, Loading } from "../../components/ui";
import { fmtDate } from "../../utils/format";

export default function AuditLog() {
  const [rows, setRows] = useState(null);
  const [q, setQ] = useState("");
  const [error, setError] = useState("");
  useEffect(() => { api.get("/api/admin/audit-logs", { params: { limit: 500 } }).then((r) => setRows(r.data)).catch((e) => setError(errorMessage(e))); }, []);
  const shown = (rows || []).filter((r) => !q || `${r.action} ${r.user} ${r.session_id}`.toLowerCase().includes(q.toLowerCase()));
  return (
    <div className="page">
      <div className="page-head"><div><h1>Assessment audit log</h1><p>Logins, AI requests, test runs, bug injections, submissions and admin changes.</p></div>
        <input style={{ width: 260 }} placeholder="Filter by action, user, session" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      <Alert>{error}</Alert>
      {!rows ? <Loading /> : (
        <div className="card table-wrap">
          <table>
            <thead><tr><th>Time</th><th>Action</th><th>User</th><th>Session</th><th>Details</th><th>IP</th></tr></thead>
            <tbody>{shown.map((r) => (
              <tr key={r.id}><td className="small">{fmtDate(r.created_at)}</td><td><span className="badge">{r.action}</span></td>
                <td className="small">{r.user || "-"}</td><td>{r.session_id || "-"}</td>
                <td className="mono small">{JSON.stringify(r.details)}</td><td className="small subtle">{r.ip_address}</td></tr>
            ))}</tbody>
          </table>
        </div>
      )}
    </div>
  );
}
