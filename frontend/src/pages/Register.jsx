import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { errorMessage } from "../api/client";
import { Brand } from "../components/AdminLayout";
import { Alert, Spinner } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { ThemeToggle } from "../context/ThemeContext";

export default function Register() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={user.role === "admin" ? "/admin" : "/candidate"} replace />;

  async function submit(e) {
    e.preventDefault();
    setError("");
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await register(fullName.trim(), email.trim(), password);
      navigate("/login", { replace: true, state: { registered: true } });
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
          <div className="eyebrow">JOIN THE CODING CHALLENGE</div>
          <h1>Build. Test. Debug. Grow.</h1>
          <p className="muted">Create your candidate account and put your problem-solving skills to the test.</p>
        </section>
        <form className="login-form" onSubmit={submit}>
          <div className="row between"><h2 style={{ margin: 0 }}>Create an account</h2><ThemeToggle /></div>
          <p className="muted" style={{ margin: 0 }}>Register as a candidate to get started.</p>
          <Alert type="error">{error}</Alert>
          <div>
            <label htmlFor="fullName">Full name</label>
            <input id="fullName" type="text" autoComplete="name" value={fullName} onChange={(e) => setFullName(e.target.value)} minLength={2} maxLength={255} required />
          </div>
          <div>
            <label htmlFor="registerEmail">Email</label>
            <input id="registerEmail" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          <div>
            <label htmlFor="registerPassword">Password</label>
            <input id="registerPassword" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} maxLength={72} required />
            <small className="muted">Use at least 8 characters.</small>
          </div>
          <div>
            <label htmlFor="confirmPassword">Confirm password</label>
            <input id="confirmPassword" type="password" autoComplete="new-password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} minLength={8} maxLength={72} required />
          </div>
          <button className="btn primary" type="submit" disabled={busy}>{busy && <Spinner />} Create account</button>
          <p className="muted" style={{ textAlign: "center", margin: 0 }}>Already have an account? <Link to="/login">Sign in</Link></p>
        </form>
      </div>
    </div>
  );
}
