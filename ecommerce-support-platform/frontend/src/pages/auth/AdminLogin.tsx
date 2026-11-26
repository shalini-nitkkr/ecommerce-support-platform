import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Field } from "../../components/ui";
import { useAuth } from "../../context/AuthContext";
import { toProblem } from "../../services/api";
import AuthShell from "./AuthShell";

export default function AdminLogin() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={user.role === "CUSTOMER" ? "/" : "/admin"} replace />;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password, true); // staff-login endpoint rejects customers server-side
      navigate("/admin", { replace: true });
    } catch (err) {
      setError(toProblem(err).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title="Support console" subtitle="Sign in with your staff account."
      footer={<Link className="underline" to="/login">Back to customer sign in</Link>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <p role="alert" className="rounded-md border border-rose-300 bg-rose-50 px-3 py-2 text-sm text-rose-900">{error}</p>}
        <Field id="email" label="Work email"><input id="email" type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" required /></Field>
        <Field id="password" label="Password"><input id="password" type="password" className="input" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required /></Field>
        <button className="btn-primary w-full" disabled={busy || !email || !password}>{busy ? "Signing in..." : "Open console"}</button>
      </form>
    </AuthShell>
  );
}
