import { useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import EscalationDecision from "../../components/EscalationDecision";
import { Badge, ErrorState, KeyValue, PageHeader, Skeleton } from "../../components/ui";
import { useToast } from "../../context/ToastContext";
import { useFetch } from "../../hooks/useFetch";
import { api, toProblem } from "../../services/api";
import type { Decision, Escalation, Priority, TicketDetail, TicketStatus } from "../../types";
import { fmtDate, fmtTime, inr, label, orderRef } from "../../utils/format";

const STATUSES: TicketStatus[] = ["OPEN", "PENDING", "ESCALATED", "RESOLVED", "CLOSED"];
const PRIORITIES: Priority[] = ["LOW", "MEDIUM", "HIGH", "URGENT"];
const who = { CUSTOMER: "Customer", AI_AGENT: "AI assistant", SUPPORT_AGENT: "Support" } as const;
const tone = { CUSTOMER: "bg-white border-paper-line", AI_AGENT: "bg-paper border-paper-line", SUPPORT_AGENT: "bg-saffron-50 border-orange-200" } as const;

export default function AdminTicketDetail() {
  const { id } = useParams();
  const toast = useToast();
  const { data: t, loading, error, reload } = useFetch(() => api.get<TicketDetail>(`/api/tickets/${id}`).then((r) => r.data), [id]);
  const [note, setNote] = useState("");
  const [reply, setReply] = useState("");
  const [busy, setBusy] = useState(false);
  const [decision, setDecision] = useState<{ esc: Escalation; choice: Exclude<Decision, "PENDING"> } | null>(null);

  async function run(action: () => Promise<unknown>, ok: string) {
    setBusy(true);
    try { await action(); toast("success", ok); await reload(); } catch (e) { toast("error", toProblem(e).message); } finally { setBusy(false); }
  }
  const patch = (body: object, ok: string) => run(() => api.patch(`/api/tickets/${id}`, body), ok);
  const addNote = (e: FormEvent) => { e.preventDefault(); if (note.trim()) void run(async () => { await api.post(`/api/tickets/${id}/notes`, { content: note }); setNote(""); }, "Note added."); };
  const sendReply = (e: FormEvent) => { e.preventDefault(); if (reply.trim()) void run(async () => { await api.post(`/api/tickets/${id}/messages`, { content: reply }); setReply(""); }, "Reply sent."); };

  const pending = t?.escalations.find((e) => e.decision === "PENDING" || e.decision === "MORE_INFO_REQUESTED");

  return (
    <>
      <Link to="/admin/tickets" className="mb-3 inline-block text-sm font-semibold text-brand-700 underline">All tickets</Link>
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={5} /> : t && (
        <>
          <PageHeader title={`#${t.id} ${t.subject}`} actions={<div className="flex gap-2"><Badge value={t.priority} /><Badge value={t.status} /></div>} />
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-6 lg:col-span-2">
              <section>
                <h2 className="mb-2 font-bold">Conversation</h2>
                <div className="card max-h-[55vh] space-y-3 overflow-y-auto p-4">
                  {t.messages.map((m) => (
                    <div key={m.id} className={`rounded-md border px-3 py-2 ${tone[m.sender_type]}`}>
                      <p className="text-xs font-semibold text-ink-500">{who[m.sender_type]} - {fmtTime(m.created_at)}</p>
                      <p className="whitespace-pre-wrap break-words text-sm">{m.content}</p>
                    </div>
                  ))}
                </div>
                <form onSubmit={sendReply} className="mt-2 flex gap-2">
                  <input aria-label="Reply to customer" className="input" placeholder="Reply to customer (visible to them)..." value={reply} maxLength={2000} onChange={(e) => setReply(e.target.value)} />
                  <button className="btn-primary" disabled={busy || !reply.trim()}>Send</button>
                </form>
              </section>

              <section>
                <h2 className="mb-2 font-bold">Internal notes <span className="text-xs font-normal text-ink-500">(never shown to customers)</span></h2>
                <div className="card space-y-3 p-4">
                  {t.internal_notes.length === 0 && <p className="text-sm text-ink-500">No notes yet.</p>}
                  {t.internal_notes.map((n) => <div key={n.id} className="border-l-4 border-orange-300 pl-3"><p className="text-xs font-semibold text-ink-500">{n.author_name} - {fmtTime(n.created_at)}</p><p className="whitespace-pre-wrap text-sm">{n.content}</p></div>)}
                  <form onSubmit={addNote} className="flex gap-2"><input aria-label="Internal note" className="input" placeholder="Add an internal note..." value={note} maxLength={2000} onChange={(e) => setNote(e.target.value)} /><button className="btn-secondary" disabled={busy || !note.trim()}>Add note</button></form>
                </div>
              </section>
            </div>

            <aside className="space-y-4">
              <div className="card space-y-3 p-4">
                <h3 className="font-bold">Actions</h3>
                <div><label htmlFor="st" className="label">Status</label>
                  <select id="st" className="input" value={t.status} disabled={busy} onChange={(e) => patch({ status: e.target.value }, "Status updated.")}>{STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}</select></div>
                <div><label htmlFor="pr" className="label">Priority</label>
                  <select id="pr" className="input" value={t.priority} disabled={busy} onChange={(e) => patch({ priority: e.target.value }, "Priority updated.")}>{PRIORITIES.map((s) => <option key={s} value={s}>{label(s)}</option>)}</select></div>
                <button className="btn-secondary w-full" disabled={busy || t.status === "RESOLVED"} onClick={() => patch({ status: "RESOLVED" }, "Ticket resolved.")}>Resolve ticket</button>
              </div>

              {t.escalations.length > 0 && (
                <div className="card space-y-3 border-orange-300 p-4">
                  <h3 className="font-bold">Escalation</h3>
                  {t.escalations.map((e) => (
                    <div key={e.id} className="space-y-2 text-sm">
                      <div className="flex items-center justify-between"><span className="font-semibold">Case #{e.id}</span><Badge value={e.decision} /></div>
                      <p>{e.summary}</p><p className="text-xs text-ink-500">{e.reason}</p>
                      {e.internal_note && <p className="rounded bg-paper px-2 py-1 text-xs">Note: {e.internal_note}</p>}
                    </div>
                  ))}
                  {pending && (
                    <div className="flex flex-wrap gap-2">
                      {pending.refund_id && <button className="btn-primary" onClick={() => setDecision({ esc: pending, choice: "APPROVED" })}>Approve</button>}
                      {pending.refund_id && <button className="btn-danger" onClick={() => setDecision({ esc: pending, choice: "REJECTED" })}>Reject</button>}
                      <button className="btn-secondary" onClick={() => setDecision({ esc: pending, choice: "MORE_INFO_REQUESTED" })}>Request info</button>
                    </div>
                  )}
                </div>
              )}

              <div className="card p-4"><h3 className="mb-2 font-bold">Customer</h3>
                <KeyValue items={[["Name", t.customer?.name], ["Email", t.customer?.email], ["Since", fmtDate(t.customer?.created_at)]]} /></div>
              {t.order && <div className="card p-4"><h3 className="mb-2 font-bold">Order</h3>
                <KeyValue items={[["Order", `${orderRef(t.order.id)} - ${t.order.item_name}`], ["Total", inr(t.order.total_amount)], ["Status", <Badge value={t.order.status} />], ["Delivered", fmtDate(t.order.delivery_date)], ["Return window ends", fmtDate(t.order.return_window_ends)]]} /></div>}
              <div className="card p-4"><h3 className="mb-2 font-bold">Refunds</h3>
                {t.refunds.length ? <ul className="space-y-2">{t.refunds.map((r) => <li key={r.id} className="flex items-center justify-between text-sm"><span>#{r.id} - {inr(r.amount)}</span><Badge value={r.status} /></li>)}</ul> : <p className="text-sm text-ink-500">None.</p>}</div>
            </aside>
          </div>
          <EscalationDecision escalation={decision?.esc ?? null} choice={decision?.choice ?? null} onClose={() => setDecision(null)} onDone={() => { setDecision(null); void reload(); }} />
        </>
      )}
    </>
  );
}
