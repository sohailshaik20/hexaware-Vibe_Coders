import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { errorMessage } from "../api/client";
import { Brand } from "../components/AdminLayout";
import { Alert, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { ThemeToggle } from "../context/ThemeContext";


const DEMO = [
  ["Administrator", "admin@promptforge.dev", "Forge@Admin1"],
  ["Candidate", "candidate@promptforge.dev", "Forge@2026"],
  ["Synthetic candidate", "priya.raman@promptforge.dev", "Forge@2026"],
];

export default function Login() {
  const { user, login } = useAuth();
  const nav = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  

  if (user) return <Navigate to={user.role === "admin" ? "/admin" : "/candidate"} replace />;

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const u = await login(email.trim(), password);
      nav(u.role === "admin" ? "/admin" : "/candidate");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-wrap">
        <section className="login-hero">
          <Brand />
          <div className="eyebrow">YOUR AI CODING ARENA</div>
          <h1>Prompt Smarter. <br></br> Build Faster. <br></br> Debug Better.</h1>
          <ol className="steps">
            <li><b>1</b>Collaborate with AI to turn your ideas into working code.</li>
            <li><b>2</b>Validate your solution against public and hidden test cases.</li>
            <li><b>3</b>Find and fix hidden bugs to prove your debugging skills.</li>
            <li><b>4</b>Earn a score out of 100 with transparent evaluation.</li>
          </ol>
        </section>
        <form className="login-form" onSubmit={submit}>
          <div className="row between"><h2 style={{ margin: 0 }}>Welcome back</h2><ThemeToggle /></div>
          <p className="muted" style={{ margin: 0 }}>Sign in with your administrator or candidate account.</p>
          {location.state?.registered && (
            <Alert type="success">
              Account created successfully. You can now sign in.
            </Alert>
          )}
          <Alert type="error">{error}</Alert>
          <div>
            <label htmlFor="email">Email</label>
            <input id="email" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div>
            <label htmlFor="password">Password</label>
            <input id="password" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </div>
          <button className="btn primary" type="submit" disabled={busy}>{busy && <Spinner />} Sign in</button>
          <p className="muted" style={{ textAlign: "center", margin: 0}}>New to VIBE CODERS? <Link to="/register">Create an account</Link></p>
          <div className="demo-creds">
            <div className="small muted">Demo accounts (click to fill):</div>
            {DEMO.map(([label, em, pw]) => (
              <button type="button" key={em} className="btn sm" onClick={() => { setEmail(em); setPassword(pw); }}>
                <span>{label}</span><span className="mono subtle small">{em}</span>
              </button>
            ))}
          </div>
        </form>
      </div>
    </div>
  );
}
