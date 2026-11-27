import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import api, { errorMessage } from "../../api/client";
import CodeEditor from "../../components/CodeEditor";
import ScoreBreakdown from "../../components/ScoreBreakdown";
import Timer from "../../components/Timer";
import TokenMeter from "../../components/TokenMeter";
import { ThemeToggle } from "../../context/ThemeContext";
import { Alert, Loading, Modal, Spinner, StatusBadge, UsageBadge } from "../../components/ui";
import ProblemPanel from "./ProblemPanel";
import ResultsPanel from "./ResultsPanel";
import TokenDashboard from "./TokenDashboard";
import HistoryPanel from "./HistoryPanel";

const WARNING_ALERT = {
  ok: null,
  warning: "warning",
  high: "high",
  exhausted: "error",
};

export default function Workspace() {
  const { id } = useParams();
  const nav = useNavigate();
  const [s, setS] = useState(null);
  const [history, setHistory] = useState({ prompts: [], revisions: [] });
  const [code, setCode] = useState("");
  const [editorKey, setEditorKey] = useState(0);
  const [prompt, setPrompt] = useState("");
  const [includeCode, setIncludeCode] = useState(true);
  const [explanation, setExplanation] = useState("");
  const [busy, setBusy] = useState(""); // "", generate, run, debug, finish, start, save
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(null);
  const [lastRun, setLastRun] = useState(null);
  const [modal, setModal] = useState(null); // tokens | history | finish
  const chatEnd = useRef(null);

  const loadHistory = useCallback(() => api.get(`/api/sessions/${id}/history`).then((r) => setHistory(r.data)).catch(() => {}), [id]);
  const load = useCallback(async () => {
    try {
      const { data } = await api.get(`/api/sessions/${id}`);
      setS(data);
      setCode(data.current_code || "");
      setLastRun(data.last_run);
      loadHistory();
    } catch (e) { setError(errorMessage(e)); }
  }, [id, loadHistory]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { chatEnd.current?.scrollIntoView({ behavior: "smooth" }); }, [history.prompts.length]);

  async function act(kind, fn) {
    setBusy(kind); setError("");
    try { await fn(); } catch (e) { setError(errorMessage(e)); if (e.response?.status === 409) load(); } finally { setBusy(""); }
  }

  const start = () => act("start", async () => {
    const { data } = await api.post(`/api/sessions/${id}/start`);
    setS(data); setCode(data.current_code || ""); setEditorKey((k) => k + 1);
  });

  const generate = (e) => {
    e?.preventDefault();
    if (!prompt.trim()) return;
    act("generate", async () => {
      const { data } = await api.post(`/api/sessions/${id}/ai/generate`, { prompt, code, include_code: includeCode });
      if (data.generated_code) { setCode(data.generated_code); setEditorKey((k) => k + 1); }
      setS((prev) => ({ ...prev, tokens: data.tokens, ai_enabled: data.tokens.warning_level !== "exhausted" }));
      setPrompt("");
      setNotice(data.cached ? { type: "info", text: "Identical request: answer reused from cache (0 tokens)." } : null);
      await loadHistory();
    });
  };

  const run = () => act("run", async () => {
    const { data } = await api.post(`/api/sessions/${id}/run`, { code });
    setLastRun({ ...data.run, practice: data.practice });
    if (data.debugging_activated) {
      setCode(data.buggy_code); setEditorKey((k) => k + 1);
      setNotice({ type: "high", text: data.message });
      await load();
    } else if (!data.practice) {
      setNotice(data.run.passed === data.run.total ? null : { type: "info", text: "Some tests failed. Improve your prompt and regenerate, or edit the code yourself, then run again." });
      loadHistory();
    }
  });

  const save = () => act("save", async () => {
    const { data } = await api.post(`/api/sessions/${id}/code`, { code });
    setNotice({ type: "success", text: data.revision_number ? `Saved as revision ${data.revision_number}.` : "No changes since the last revision." });
    loadHistory();
  });

  const submitDebug = () => act("debug", async () => {
    const { data } = await api.post(`/api/sessions/${id}/debug/submit`, { code, explanation });
    setLastRun(data.run);
    setNotice({ type: data.all_debug_tests_passed ? "success" : "warning", text: data.message });
    setS((prev) => ({ ...prev, debugging: { ...prev.debugging, submitted: true } }));
    loadHistory();
  });

  const finish = () => act("finish", async () => {
    await api.post(`/api/sessions/${id}/finish`);
    setModal(null);
    await load();
  });

  const retry = () => act("retry", async () => {
    const { data } = await api.post('/api/sessions/${id}/retry');

    nav('/candidate/session/${data.session_id}');
  });

  if (error && !s) return <div className="page"><Alert>{error}</Alert><Link to="/candidate">Back</Link></div>;
  if (!s) return <Loading text="Loading assessment..." />;

  const c = s.challenge;
  const finished = ["completed", "expired"].includes(s.status);
  const debugging = s.status === "debugging";

  if (s.status === "assigned") {
    return (
      <div className="page" style={{ maxWidth: 820, margin: "0 auto" }}>
        <Link to="/candidate" className="small">&larr; My assessments</Link>
        <div className="card stack">
          <h1>{c.title}</h1>
          <div className="row wrap"><span className="badge">{c.difficulty}</span><span className="badge">{s.language}</span>
            <span className="badge">{c.time_limit_minutes} minutes</span><span className="badge">{s.tokens.token_budget.toLocaleString()} token budget</span>
            <span className={`badge ${s.ai.mode === "azure" ? "good" : "mock"}`}>{s.ai.label}</span></div>
          <ol className="muted">
            <li>Read the problem and write a prompt for the AI assistant. The generated code appears in the editor.</li>
            <li>Edit the code if you like, then <strong>Run tests</strong>. Public tests show details; hidden tests show only pass/fail.</li>
            <li>Refine your prompt and regenerate until all tests pass. Every prompt and code revision is recorded.</li>
            <li>When all tests pass, a <strong>bug is injected</strong> into your code. The AI is disabled: find it, fix it, explain it and submit.</li>
            <li>Click <strong>Finish</strong> to see your explained score.</li>
          </ol>
          <Alert type="info">The timer starts when you click Start and continues even if you close the page.</Alert>
          <Alert>{error}</Alert>
          <div><button className="btn primary" onClick={start} disabled={busy === "start"}>{busy === "start" && <Spinner />} Start assessment</button></div>
        </div>
      </div>
    );
  }

  if (finished) {
    return (
      <div className="page" style={{ maxWidth: 1100, margin: "0 auto" }}>
        <Link to="/candidate" className="small">&larr; My assessments</Link>
        <div className="row"><h1 style={{ margin: 0 }}>{c.title}</h1><StatusBadge status={s.status} /></div>
        {s.status === "expired" && <Alert type="warning">Time ran out. The score was calculated from the work recorded before the deadline.</Alert>}
        <div className="card"><ScoreBreakdown score={s.score} /></div>
        <div className="grid cols-2">
          <div className="card"><h3>Your final code</h3><pre>{s.current_code}</pre></div>
          <div className="card"><h3>Token usage</h3><TokenMeter tokens={s.tokens} /><div className="small muted" style={{ marginTop: 8 }}>{s.tokens.ai_calls} AI calls, {s.tokens.cache_hits} cache hits.</div></div>
        </div>
      <div className="row" style={{ marginTop: 20, gap: 12}}>
        <button
          className="btn"
          onClick={retry}
          disabled={busy === "retry"}
          style={{
            background: "#7C3AED",
            color: "#FFFFFF",
            border: "1px solid #7C3AED",
            fonmtWeight: 600
          }}
        >
          {busy === "retry" ? <Spinner /> : "@"}
          {" "}Try Again
        </button>

        <Link
          tp="/candidate"
          className="btn"
          style={{
            background: "#334155",
            color: "#FFFFFF",
            border: "1px solid #475569"
          }}
        >
          Back to assessments
        </Link>
      </div>
    </div>
    );
  }

  const tokens = s.tokens;
  const warnType = WARNING_ALERT[tokens.warning_level];
  const usageByReq = Object.fromEntries(tokens.per_request.map((r) => [r.request_number, r]));

  return (
    <div className="ws">
      <div className="ws-top">
        <Link to="/candidate" className="small">&larr; Back</Link>
        <span className="title">{c.title}</span>
        <div className="stages" aria-label="Assessment stage">
          <span className={`stage ${debugging ? "done" : "current"}`}>1 Coding</span>
          <span className={`stage ${debugging ? "current debug" : ""}`}>2 Debugging</span>
          <span className="stage">3 Score</span>
        </div>
        <div className="grow" />
        <TokenMeter tokens={tokens} compact onClick={() => setModal("tokens")} />
        <Timer deadline={s.deadline_at} onExpire={load} />
        <button className="btn sm" onClick={() => { loadHistory(); setModal("history"); }}>History</button>
        <button className="btn sm" onClick={() => setModal("tokens")}>Tokens</button>
        <ThemeToggle />
        <button className="btn sm success" onClick={() => setModal("finish")}>Finish</button>
      </div>

      {(error || notice || warnType) && (
        <div style={{ padding: "8px 10px 0", display: "flex", flexDirection: "column", gap: 6 }}>
          <Alert onClose={() => setError("")}>{error}</Alert>
          {notice && <Alert type={notice.type} onClose={() => setNotice(null)}>{notice.text}</Alert>}
          {warnType && <Alert type={warnType}>{tokens.warning_message}</Alert>}
        </div>
      )}

      <div className="ws-body">
        <ProblemPanel challenge={c} />

        <div className="center-col">
          <div className="panel editor-panel">
            <div className="panel-head">
              <span>Code editor <span className="subtle small">({s.language})</span></span>
              <div className="row">
                <button className="btn sm" onClick={save} disabled={!!busy}>{busy === "save" && <Spinner />} Save revision</button>
                <button className="btn sm accent" onClick={run} disabled={!!busy || !code.trim()}>
                  {busy === "run" && <Spinner />} {debugging ? "Run public tests" : "Run tests"}
                </button>
              </div>
            </div>
            {debugging && (
              <div className="debug-banner">
                <strong>Debugging stage: a bug has been injected into your code.</strong>
                <span className="small">Find and fix it yourself (the AI assistant is disabled). Describe the bug: what was wrong and on which line.
                  "Run public tests" is a practice run; "Submit fix" runs the hidden debugging tests and is scored.</span>
                <div className="row">
                  <textarea rows={2} placeholder="Explain the bug you found and how you fixed it..." value={explanation} onChange={(e) => setExplanation(e.target.value)} aria-label="Bug explanation" />
                  <button className="btn success" onClick={submitDebug} disabled={!!busy}>{busy === "debug" && <Spinner />} Submit fix</button>
                </div>
              </div>
            )}
            <div className="editor-wrap">
              <CodeEditor value={code} onChange={setCode} language={s.language} editorKey={`${editorKey}`} />
            </div>
          </div>
          <ResultsPanel run={lastRun} busy={busy === "run" || busy === "debug"} />
        </div>

        <div className="panel chat-panel">
          <div className="panel-head">
            <span>Forge Assistant</span>
            <span className={`badge ${s.ai.mode === "azure" ? "good" : "mock"}`} title={s.ai.token_counts}>{s.ai.mode === "azure" ? "Azure OpenAI GPT-4o" : "MOCK AI"}</span>
          </div>
          <div className="panel-body chat">
            {history.prompts.length === 0 && (
              <div className="empty small">Describe the program you need. Strong prompts state the task, the exact input/output format, edge cases and constraints.</div>
            )}
            {history.prompts.map((p) => {
              const u = usageByReq[p.request_number];
              return (
                <div key={p.request_number} className="stack" style={{ gap: 6 }}>
                  <div className="msg user">{p.prompt}</div>
                  <div className="msg ai">
                    <div style={{ whiteSpace: "pre-wrap" }}>{(p.response || "").replace(/```[\s\S]*?```/g, "[code inserted into the editor]")}</div>
                    <div className="meta">
                      <span className="badge">#{p.request_number}</span>
                      {u && <UsageBadge source={u.usage_source} estimated={u.is_estimated} />}
                      {u && <span className="badge">{u.input_tokens} in / {u.output_tokens} out</span>}
                      {p.generated_code && !debugging && (
                        <button className="btn sm" onClick={() => { setCode(p.generated_code); setEditorKey((k) => k + 1); }}>Load this code</button>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
            {busy === "generate" && <div className="msg ai row"><Spinner /> Generating code...</div>}
            <div ref={chatEnd} />
          </div>
          <form className="chat-input" onSubmit={generate}>
            {debugging ? (
              <div className="small muted">The AI assistant is disabled during the debugging stage.</div>
            ) : (
              <>
                <textarea rows={4} placeholder={s.ai_enabled ? "e.g. Write a Python program that reads n and n integers from stdin and prints..." : "Token budget exhausted - AI requests are disabled."}
                  value={prompt} onChange={(e) => setPrompt(e.target.value)} disabled={!s.ai_enabled || busy === "generate"} aria-label="Prompt"
                  onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) generate(e); }} />
                <div className="row between">
                  <label className="check small" title="Send the code currently in the editor with your prompt">
                    <input type="checkbox" checked={includeCode} onChange={(e) => setIncludeCode(e.target.checked)} /> Include my current code
                  </label>
                  <button className="btn primary" disabled={!s.ai_enabled || !!busy || prompt.trim().length < 10}>
                    {busy === "generate" && <Spinner />} {history.prompts.length ? "Refine & regenerate" : "Generate code"}
                  </button>
                </div>
                <div className="small subtle">Ctrl+Enter to send. ~{Math.ceil(prompt.length / 4)} prompt tokens.</div>
              </>
            )}
          </form>
        </div>
      </div>

      {modal === "tokens" && <Modal title="Token usage dashboard" onClose={() => setModal(null)}><TokenDashboard sessionId={id} ai={s.ai} /></Modal>}
      {modal === "history" && (
        <Modal title="Prompt and code revision history" onClose={() => setModal(null)}>
          <HistoryPanel history={history} language={s.language}
            onLoad={(codeText) => { setCode(codeText); setEditorKey((k) => k + 1); setModal(null); }} />
        </Modal>
      )}
      {modal === "finish" && (
        <Modal title="Finish the assessment?" narrow onClose={() => setModal(null)}>
          <div className="stack">
            <p style={{ margin: 0 }}>Your score is calculated from everything recorded so far. You cannot make further changes.</p>
            {!debugging && <Alert type="warning">You have not reached the debugging stage yet (all tests must pass first) - debugging points will be 0.</Alert>}
            {debugging && !s.debugging?.submitted && <Alert type="warning">You have not submitted a debugging fix yet.</Alert>}
            <div className="row"><button className="btn success" onClick={finish} disabled={busy === "finish"}>{busy === "finish" && <Spinner />} Finish and see my score</button>
              <button className="btn" onClick={() => setModal(null)}>Keep working</button></div>
          </div>
        </Modal>
      )}
    </div>
  );
}

