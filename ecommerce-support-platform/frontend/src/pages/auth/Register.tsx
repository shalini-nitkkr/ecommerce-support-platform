import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Field } from "../../components/ui";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { toProblem } from "../../services/api";
import AuthShell from "./AuthShell";

export default function Register() {
  const { user, register } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault();
    const local: Record<string, string> = {};
    if (form.name.trim().length < 2) local.name = "Enter your full name.";
    if (!/^\S+@\S+\.\S+$/.test(form.email)) local.email = "Enter a valid email address.";
    if (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) local.password = "Use at least 8 characters with a letter and a number.";
    setErrors(local);
    if (Object.keys(local).length) return;
    setBusy(true);
    setError(null);
    try {
      await register(form.name.trim(), form.email.trim(), form.password);
      toast("success", "Account created. Welcome!");
      navigate("/", { replace: true });
    } catch (err) {
      const p = toProblem(err);
      setErrors(p.fields);
      setError(p.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title="Create your account" subtitle="It takes a minute."
      footer={<><span>Already registered? </span><Link className="font-semibold text-brand-700 underline" to="/login">Sign in</Link></>}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <p role="alert" className="rounded-md border border-rose-300 bg-rose-50 px-3 py-2 text-sm text-rose-900">{error}</p>}
        <Field id="name" label="Full name" error={errors.name}><input id="name" className="input" value={form.name} onChange={set("name")} autoComplete="name" /></Field>
        <Field id="email" label="Email" error={errors.email}><input id="email" type="email" className="input" value={form.email} onChange={set("email")} autoComplete="email" /></Field>
        <Field id="password" label="Password" error={errors.password}><input id="password" type="password" className="input" value={form.password} onChange={set("password")} autoComplete="new-password" /></Field>
        <button className="btn-primary w-full" disabled={busy}>{busy ? "Creating account..." : "Create account"}</button>
      </form>
    </AuthShell>
  );
}
