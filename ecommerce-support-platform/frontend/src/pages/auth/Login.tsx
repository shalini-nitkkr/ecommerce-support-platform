import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Field } from "../../components/ui";
import { useAuth } from "../../context/AuthContext";
import { toProblem } from "../../services/api";
import AuthShell from "./AuthShell";

export default function Login() {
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
      const u = await login(email, password);
      navigate(u.role === "CUSTOMER" ? "/" : "/admin", { replace: true });
    } catch (err) {
      setError(toProblem(err).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title="Sign in" subtitle="Welcome back. Sign in to see your orders and tickets."
      footer={<><span>New here? </span><Link className="font-semibold text-brand-700 underline" to="/register">Create an account</Link><br /><Link className="mt-2 inline-block underline" to="/admin/login">Support staff sign in</Link></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <p role="alert" className="rounded-md border border-rose-300 bg-rose-50 px-3 py-2 text-sm text-rose-900">{error}</p>}
        <Field id="email" label="Email"><input id="email" type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required /></Field>
        <Field id="password" label="Password"><input id="password" type="password" className="input" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required /></Field>
        <button className="btn-primary w-full" disabled={busy || !email || !password}>{busy ? "Signing in..." : "Sign in"}</button>
      </form>
    </AuthShell>
  );
}
