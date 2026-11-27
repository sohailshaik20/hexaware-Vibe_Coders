import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import api, { errorMessage } from "../../api/client";
import { Alert, Loading, Spinner, Tabs } from "../../components/ui";

const LANGS = ["python", "javascript"];
const CRITERIA = [
  ["problem_understanding", "Problem understanding (10)"],
  ["io_requirements", "Input/output requirements (10)"],
  ["edge_cases", "Edge case coverage (10)"],
  ["constraints", "Constraints and expected behaviour (10)"],
];

const EMPTY = {
  title: "", difficulty: "easy", description: "", input_format: "", output_format: "", constraints: "",
  examples: [], supported_languages: ["python"], time_limit_minutes: 45, token_budget: 12000, is_active: true,
  rubric: {}, starter_code: {}, reference_solution: {}, mock_naive_solution: {}, bug_config: { preferred_operators: [] },
  test_cases: [],
};

// rubric <-> editable text: one aspect per line, "label: keyword, keyword"
function rubricToText(r = {}) {
  return Object.fromEntries(CRITERIA.map(([k]) => {
    const c = r[k] || {};
    return [k, (c.groups || []).map((g, i) => `${(c.labels || [])[i] || g[0]}: ${g.join(", ")}`).join("\n")];
  }));
}
function textToRubric(texts, improvement) {
  const out = {};
  for (const [k] of CRITERIA) {
    const labels = [], groups = [];
    for (const line of (texts[k] || "").split("\n").map((l) => l.trim()).filter(Boolean)) {
      const idx = line.indexOf(":");
      const label = idx > 0 ? line.slice(0, idx).trim() : line;
      const kws = (idx > 0 ? line.slice(idx + 1) : line).split(",").map((s) => s.trim().toLowerCase()).filter(Boolean);
      if (kws.length) { labels.push(label); groups.push(kws); }
    }
    out[k] = { labels, groups };
  }
  out.improvement = improvement;
  return out;
}

export default function ChallengeEditor() {
  const { id } = useParams();
  const nav = useNavigate();
  const isNew = !id;
  const [form, setForm] = useState(isNew ? EMPTY : null);
  const [rubricText, setRubricText] = useState(rubricToText());
  const [improvement, setImprovement] = useState({ similarity_threshold: 0.75, max_efficient_prompts: 4 });
  const [examplesText, setExamplesText] = useState("[]");
  const [bugText, setBugText] = useState("{}");
  const [tab, setTab] = useState("details");
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [saving, setSaving] = useState(false);
  const [validation, setValidation] = useState(null);
  const [validating, setValidating] = useState(false);

  useEffect(() => {
    if (isNew) return;
    api.get(`/api/admin/challenges/${id}`).then(({ data }) => {
      setForm(data);
      setRubricText(rubricToText(data.rubric));
      setImprovement({ similarity_threshold: 0.75, max_efficient_prompts: 4, ...(data.rubric?.improvement || {}) });
      setExamplesText(JSON.stringify(data.examples, null, 2));
      setBugText(JSON.stringify(data.bug_config, null, 2));
    }).catch((e) => setError(errorMessage(e)));
  }, [id, isNew]);

  if (!form) return error ? <div className="page"><Alert>{error}</Alert></div> : <Loading />;
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const setLangCode = (field, lang, v) => setForm((f) => ({ ...f, [field]: { ...(f[field] || {}), [lang]: v } }));
  const setTc = (i, k, v) => setForm((f) => ({ ...f, test_cases: f.test_cases.map((t, j) => (j === i ? { ...t, [k]: v } : t)) }));

  async function save() {
    setError(""); setOk("");
    let examples, bug_config;
    try { examples = JSON.parse(examplesText || "[]"); } catch { return setError("Examples must be valid JSON (a list)."); }
    try { bug_config = JSON.parse(bugText || "{}"); } catch { return setError("Bug configuration must be valid JSON."); }
    const payload = {
      ...form, examples, bug_config, rubric: textToRubric(rubricText, improvement),
      time_limit_minutes: Number(form.time_limit_minutes), token_budget: Number(form.token_budget),
      test_cases: form.test_cases.map((t, i) => ({ kind: t.kind, name: t.name, input_data: t.input_data, expected_output: t.expected_output, order_index: i })),
    };
    setSaving(true);
    try {
      const { data } = isNew ? await api.post("/api/admin/challenges", payload) : await api.put(`/api/admin/challenges/${id}`, payload);
      setOk("Challenge saved.");
      if (isNew) nav(`/admin/challenges/${data.id}`, { replace: true });
      else setForm(data);
    } catch (e) { setError(errorMessage(e)); } finally { setSaving(false); }
  }

  async function validate() {
    setValidating(true); setValidation(null); setError("");
    try { setValidation((await api.post(`/api/admin/challenges/${id}/validate`)).data); }
    catch (e) { setError(errorMessage(e)); } finally { setValidating(false); }
  }

  return (
    <div className="page">
      <div className="page-head">
        <div><Link to="/admin/challenges" className="small">&larr; All challenges</Link><h1>{isNew ? "New challenge" : form.title}</h1></div>
        <div className="row">
          {!isNew && <button className="btn" onClick={validate} disabled={validating}>{validating && <Spinner />} Validate reference solution</button>}
          <button className="btn primary" onClick={save} disabled={saving}>{saving && <Spinner />} Save challenge</button>
        </div>
      </div>
      <Alert onClose={() => setError("")}>{error}</Alert>
      <Alert type="success" onClose={() => setOk("")}>{ok}</Alert>
      {validation && (
        <div className="card">
          <h3>Validation (reference solution vs all test cases, run in the sandbox)</h3>
          {Object.entries(validation).map(([lang, r]) => (
            <div key={lang} style={{ marginTop: 8 }}>
              <strong>{lang}:</strong>{" "}
              {r.error ? <span className="badge bad">{r.error}</span> :
                <span className={`badge ${r.passed === r.total ? "good" : "bad"}`}>{r.passed}/{r.total} passed ({r.execution_mode})</span>}
              {r.failures?.map((f) => <pre key={f.name}>{f.kind} "{f.name}": {f.status} expected={JSON.stringify(f.expected)} actual={JSON.stringify(f.actual)} {f.stderr}</pre>)}
            </div>
          ))}
        </div>
      )}
      <div className="card">
        <Tabs active={tab} onChange={setTab} tabs={[["details", "Details"], ["tests", `Test cases (${form.test_cases.length})`], ["code", "Solutions & bug"], ["rubric", "Scoring rubric"]]} />

        {tab === "details" && (
          <div className="grid cols-2">
            <div>
              <div className="field"><label>Title</label><input value={form.title} onChange={(e) => set("title", e.target.value)} /></div>
              <div className="grid cols-3">
                <div className="field"><label>Difficulty</label>
                  <select value={form.difficulty} onChange={(e) => set("difficulty", e.target.value)}>{["easy", "medium", "hard"].map((d) => <option key={d}>{d}</option>)}</select></div>
                <div className="field"><label>Time limit (minutes)</label><input type="number" min={5} value={form.time_limit_minutes} onChange={(e) => set("time_limit_minutes", e.target.value)} /></div>
                <div className="field"><label>Token budget</label><input type="number" min={500} step={500} value={form.token_budget} onChange={(e) => set("token_budget", e.target.value)} /></div>
              </div>
              <div className="field"><label>Supported languages</label>
                <div className="row">{LANGS.map((l) => (
                  <label key={l} className="check"><input type="checkbox" checked={form.supported_languages.includes(l)}
                    onChange={(e) => set("supported_languages", e.target.checked ? [...form.supported_languages, l] : form.supported_languages.filter((x) => x !== l))} /> {l}</label>
                ))}</div></div>
              <div className="field"><label className="check"><input type="checkbox" checked={form.is_active} onChange={(e) => set("is_active", e.target.checked)} /> Active</label></div>
              <div className="field"><label>Problem statement (Markdown-style text)</label><textarea rows={8} value={form.description} onChange={(e) => set("description", e.target.value)} /></div>
            </div>
            <div>
              <div className="field"><label>Input format</label><textarea rows={3} value={form.input_format} onChange={(e) => set("input_format", e.target.value)} /></div>
              <div className="field"><label>Output format</label><textarea rows={3} value={form.output_format} onChange={(e) => set("output_format", e.target.value)} /></div>
              <div className="field"><label>Constraints</label><textarea rows={3} value={form.constraints} onChange={(e) => set("constraints", e.target.value)} /></div>
              <div className="field"><label>Examples (JSON list of {"{input, output, explanation}"})</label><textarea className="code" rows={8} value={examplesText} onChange={(e) => setExamplesText(e.target.value)} /></div>
            </div>
          </div>
        )}

        {tab === "tests" && (
          <div className="stack">
            <p className="muted small" style={{ margin: 0 }}>
              <strong>Public</strong> tests are shown to candidates. <strong>Hidden</strong> tests are only reported as pass/fail.
              <strong> Debug</strong> tests evaluate the debugging stage. Output is compared after trimming trailing whitespace.
            </p>
            {form.test_cases.map((t, i) => (
              <div key={i} className="card" style={{ padding: 12, boxShadow: "none" }}>
                <div className="row" style={{ marginBottom: 8 }}>
                  <select style={{ width: 120 }} value={t.kind} onChange={(e) => setTc(i, "kind", e.target.value)}>
                    <option value="public">public</option><option value="hidden">hidden</option><option value="debug">debug</option>
                  </select>
                  <input placeholder="Test name" value={t.name} onChange={(e) => setTc(i, "name", e.target.value)} />
                  <button className="btn sm danger" onClick={() => set("test_cases", form.test_cases.filter((_, j) => j !== i))}>Remove</button>
                </div>
                <div className="grid cols-2">
                  <div><label>Input (stdin)</label><textarea className="code" rows={3} value={t.input_data} onChange={(e) => setTc(i, "input_data", e.target.value)} /></div>
                  <div><label>Expected output (stdout)</label><textarea className="code" rows={3} value={t.expected_output} onChange={(e) => setTc(i, "expected_output", e.target.value)} /></div>
                </div>
              </div>
            ))}
            <div className="row">
              {["public", "hidden", "debug"].map((k) => (
                <button key={k} className="btn" onClick={() => set("test_cases", [...form.test_cases, { kind: k, name: "", input_data: "", expected_output: "" }])}>+ Add {k} test</button>
              ))}
            </div>
            <div className="small subtle">Changes are stored when you click "Save challenge".</div>
          </div>
        )}

        {tab === "code" && (
          <div className="stack">
            {form.supported_languages.map((lang) => (
              <div key={lang} className="grid cols-3">
                {[["starter_code", "Starter code"], ["reference_solution", "Reference solution (hidden)"], ["mock_naive_solution", "Mock-AI naive solution (hidden)"]].map(([f, label]) => (
                  <div key={f}><label>{label} - {lang}</label>
                    <textarea className="code" rows={14} value={(form[f] || {})[lang] || ""} onChange={(e) => setLangCode(f, lang, e.target.value)} /></div>
                ))}
              </div>
            ))}
            <div>
              <label>Bug injection configuration (JSON, hidden from candidates)</label>
              <div className="small muted" style={{ marginBottom: 4 }}>
                preferred_operators: tried first, in order - remove_dedup, flip_comparison, off_by_one_index, wrong_initial_value,
                boundary_constant, swap_min_max, reverse_sort. fallback.&lt;language&gt;: the known buggy reference used when no mutation of the candidate's code breaks a debug test.
              </div>
              <textarea className="code" rows={12} value={bugText} onChange={(e) => setBugText(e.target.value)} />
            </div>
          </div>
        )}

        {tab === "rubric" && (
          <div className="stack">
            <p className="muted small" style={{ margin: 0 }}>
              Each criterion is worth 10 points, split evenly across its aspects. An aspect counts as covered when the prompt contains
              any of its keywords (case-insensitive). One aspect per line, in the form <code>label: keyword, keyword</code>.
            </p>
            <div className="grid cols-2">
              {CRITERIA.map(([k, label]) => (
                <div key={k}><label>{label}</label>
                  <textarea className="code" rows={6} value={rubricText[k]} onChange={(e) => setRubricText({ ...rubricText, [k]: e.target.value })} /></div>
              ))}
            </div>
            <div className="grid cols-3">
              <div><label>Near-duplicate prompt similarity threshold (0-1)</label>
                <input type="number" step="0.05" min="0.3" max="1" value={improvement.similarity_threshold} onChange={(e) => setImprovement({ ...improvement, similarity_threshold: Number(e.target.value) })} /></div>
              <div><label>Prompts allowed before efficiency penalty</label>
                <input type="number" min="1" value={improvement.max_efficient_prompts} onChange={(e) => setImprovement({ ...improvement, max_efficient_prompts: Number(e.target.value) })} /></div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
