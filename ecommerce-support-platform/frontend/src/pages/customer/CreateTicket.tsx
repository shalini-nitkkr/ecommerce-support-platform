import { useState, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ErrorState, Field, PageHeader } from "../../components/ui";
import { useToast } from "../../context/ToastContext";
import { useFetch } from "../../hooks/useFetch";
import { api, toProblem } from "../../services/api";
import type { Order, Ticket } from "../../types";
import { orderRef } from "../../utils/format";

const CATEGORIES = ["ORDER", "REFUND", "DELIVERY", "PAYMENT", "PRODUCT", "ACCOUNT", "OTHER"];

export default function CreateTicket() {
  const navigate = useNavigate();
  const toast = useToast();
  const preset = (useLocation().state as { orderId?: number } | null)?.orderId;
  const orders = useFetch(() => api.get<Order[]>("/api/orders").then((r) => r.data));
  const [form, setForm] = useState({ category: preset ? "ORDER" : "REFUND", subject: "", description: "", order_id: preset ? String(preset) : "" });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => setForm({ ...form, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault();
    const local: Record<string, string> = {};
    if (form.subject.trim().length < 3) local.subject = "Add a short subject (at least 3 characters).";
    if (form.description.trim().length < 3) local.description = "Tell us what happened.";
    setErrors(local);
    if (Object.keys(local).length) return;
    setBusy(true);
    setError(null);
    try {
      const { data } = await api.post<Ticket>("/api/tickets", {
        category: form.category, subject: form.subject.trim(), description: form.description.trim(),
        order_id: form.order_id ? Number(form.order_id) : null,
      });
      toast("success", "Ticket created.");
      navigate(`/tickets/${data.id}`);
    } catch (err) {
      const p = toProblem(err);
      setErrors(p.fields);
      setError(p.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title="Create a ticket" subtitle="Describe the problem. You can then chat with our assistant on the ticket page." />
      <form onSubmit={submit} className="card max-w-2xl space-y-4 p-5" noValidate>
        {error && <ErrorState message={error} />}
        <div className="grid gap-4 sm:grid-cols-2">
          <Field id="category" label="Category" error={errors.category}>
            <select id="category" className="input" value={form.category} onChange={set("category")}>
              {CATEGORIES.map((c) => <option key={c} value={c}>{c.charAt(0) + c.slice(1).toLowerCase()}</option>)}
            </select>
          </Field>
          <Field id="order" label="Related order (optional)" error={errors.order_id}>
            <select id="order" className="input" value={form.order_id} onChange={set("order_id")} disabled={orders.loading}>
              <option value="">No specific order</option>
              {orders.data?.map((o) => <option key={o.id} value={o.id}>{orderRef(o.id)} - {o.item_name}</option>)}
            </select>
          </Field>
        </div>
        <Field id="subject" label="Subject" error={errors.subject}><input id="subject" className="input" maxLength={200} value={form.subject} onChange={set("subject")} /></Field>
        <Field id="description" label="Description" error={errors.description}><textarea id="description" className="input min-h-32" maxLength={5000} value={form.description} onChange={set("description")} /></Field>
        <div className="flex gap-2"><button className="btn-primary" disabled={busy}>{busy ? "Creating..." : "Create ticket"}</button><Link className="btn-secondary" to="/tickets">Cancel</Link></div>
      </form>
    </>
  );
}
