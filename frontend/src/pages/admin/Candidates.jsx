import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../../api/client";
import { Alert, Loading, Modal, Spinner, StatusBadge } from "../../components/ui";
import { fmtScore } from "../../utils/format";

export default function Candidates() {
  const [items, setItems] = useState(null);
  const [challenges, setChallenges] = useState([]);
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [showNew, setShowNew] = useState(false);
  const [assignFor, setAssignFor] = useState(null);
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [assign, setAssign] = useState({ challenge_id: "", language: "python" });
  const [busy, setBusy] = useState(false);

  const load = () => api.get("/api/admin/candidates").then((r) => setItems(r.data)).catch((e) => setError(errorMessage(e)));
  useEffect(() => {
    load();
    api.get("/api/admin/challenges").then((r) => setChallenges(r.data)).catch(() => {});
  }, []);

  async function create(e) {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      await api.post("/api/admin/candidates", form);
      setOk(`Candidate ${form.email} created.`);
      setShowNew(false); setForm({ full_name: "", email: "", password: "" }); load();
    } catch (err) { setError(errorMessage(err)); } finally { setBusy(false); }
  }

  async function doAssign(e) {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      await api.post("/api/admin/assignments", { candidate_id: assignFor.id, challenge_id: Number(assign.challenge_id), language: assign.language });
      setOk(`Challenge assigned to ${assignFor.full_name}.`);
      setAssignFor(null); load();
    } catch (err) { setError(errorMessage(err)); } finally { setBusy(false); }
  }

  async function toggle(c) {
    try { await api.patch(`/api/admin/candidates/${c.id}`, { is_active: !c.is_active }); load(); } catch (e) { setError(errorMessage(e)); }
  }

  const selected = challenges.find((c) => String(c.id) === String(assign.challenge_id));

  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Candidate management</h1><p>Create candidate accounts and assign coding challenges.</p></div>
        <button className="btn primary" onClick={() => setShowNew(true)}>+ New candidate</button>
      </div>
      <Alert onClose={() => setError("")}>{error}</Alert>
      <Alert type="success" onClose={() => setOk("")}>{ok}</Alert>
      {!items ? <Loading /> : (
        <div className="card table-wrap">
          <table>
            <thead><tr><th>Name</th><th>Email</th><th>Account</th><th>Assessments</th><th></th></tr></thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id}>
                  <td><strong>{c.full_name}</strong></td>
                  <td className="mono small">{c.email}</td>
                  <td>{c.is_active ? <span className="badge good">active</span> : <span className="badge bad">deactivated</span>}</td>
                  <td>
                    {c.sessions.length === 0 && <span className="subtle">none</span>}
                    {c.sessions.map((s) => (
                      <div key={s.session_id} className="row small" style={{ gap: 6, marginBottom: 3 }}>
                        <Link to={`/admin/results/${s.session_id}`}>{s.challenge_title}</Link><StatusBadge status={s.status} />
                        {s.score !== null && <strong>{fmtScore(s.score)}</strong>}
                      </div>
                    ))}
                  </td>
                  <td><div className="row">
                    <button className="btn sm" onClick={() => { setAssignFor(c); setAssign({ challenge_id: challenges[0]?.id || "", language: challenges[0]?.supported_languages[0] || "python" }); }}>Assign challenge</button>
                    <button className="btn sm" onClick={() => toggle(c)}>{c.is_active ? "Deactivate" : "Activate"}</button>
                  </div></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showNew && (
        <Modal title="New candidate" narrow onClose={() => setShowNew(false)}>
          <form onSubmit={create}>
            <div className="field"><label>Full name</label><input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
            <div className="field"><label>Email</label><input required type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
            <div className="field"><label>Initial password (min 8 characters)</label><input required minLength={8} type="text" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></div>
            <button className="btn primary" disabled={busy}>{busy && <Spinner />} Create candidate</button>
          </form>
        </Modal>
      )}
      {assignFor && (
        <Modal title={`Assign a challenge to ${assignFor.full_name}`} narrow onClose={() => setAssignFor(null)}>
          <form onSubmit={doAssign}>
            <div className="field"><label>Challenge</label>
              <select required value={assign.challenge_id} onChange={(e) => {
                const c = challenges.find((x) => String(x.id) === e.target.value);
                setAssign({ challenge_id: e.target.value, language: c?.supported_languages[0] || "python" });
              }}>
                {challenges.filter((c) => c.is_active).map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
              </select></div>
            <div className="field"><label>Language</label>
              <select value={assign.language} onChange={(e) => setAssign({ ...assign, language: e.target.value })}>
                {(selected?.supported_languages || ["python"]).map((l) => <option key={l}>{l}</option>)}
              </select></div>
            <button className="btn primary" disabled={busy}>{busy && <Spinner />} Assign</button>
          </form>
        </Modal>
      )}
    </div>
  );
}
