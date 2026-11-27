import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../../api/client";
import { Alert, Loading } from "../../components/ui";
import { fmtDate, fmtNum } from "../../utils/format";

export default function Challenges() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");
  const load = () => api.get("/api/admin/challenges").then((r) => setItems(r.data)).catch((e) => setError(errorMessage(e)));
  useEffect(() => { load(); }, []);

  async function remove(c) {
    if (!window.confirm(`Delete "${c.title}"? This cannot be undone.`)) return;
    try { await api.delete(`/api/admin/challenges/${c.id}`); load(); } catch (e) { setError(errorMessage(e)); }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Challenge management</h1><p>Problem statements, languages, test cases, time limits, token budgets and rubrics.</p></div>
        <Link className="btn primary" to="/admin/challenges/new">+ New challenge</Link>
      </div>
      <Alert onClose={() => setError("")}>{error}</Alert>
      {!items ? <Loading /> : (
        <div className="card table-wrap">
          <table>
            <thead><tr><th>Title</th><th>Difficulty</th><th>Languages</th><th className="num">Tests (pub / hidden / debug)</th><th className="num">Time</th><th className="num">Token budget</th><th>Status</th><th>Updated</th><th></th></tr></thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id}>
                  <td><Link to={`/admin/challenges/${c.id}`}><strong>{c.title}</strong></Link></td>
                  <td><span className="badge">{c.difficulty}</span></td>
                  <td>{c.supported_languages.join(", ")}</td>
                  <td className="num">{c.test_case_counts.public} / {c.test_case_counts.hidden} / {c.test_case_counts.debug}</td>
                  <td className="num">{c.time_limit_minutes} min</td>
                  <td className="num">{fmtNum(c.token_budget)}</td>
                  <td>{c.is_active ? <span className="badge good">active</span> : <span className="badge">inactive</span>}</td>
                  <td className="small muted">{fmtDate(c.updated_at)}</td>
                  <td className="row"><Link className="btn sm" to={`/admin/challenges/${c.id}`}>Edit</Link><button className="btn sm danger" onClick={() => remove(c)}>Delete</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
