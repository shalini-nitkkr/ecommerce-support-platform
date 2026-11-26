import { Link, useParams } from "react-router-dom";
import { Badge, ErrorState, KeyValue, PageHeader, Skeleton } from "../../components/ui";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { Refund, RefundStatus } from "../../types";
import { fmtDate, inr, orderRef } from "../../utils/format";

const steps: { key: string; title: string; text: string }[] = [
  { key: "requested", title: "Requested", text: "We received your request." },
  { key: "review", title: "Checked", text: "Our system validated the order and policy." },
  { key: "decision", title: "Decision", text: "Approved automatically, or by a specialist for amounts above ₹5,000." },
  { key: "paid", title: "Refunded", text: "Money returns to your original payment method in 5-7 business days." },
];

function progress(s: RefundStatus): number {
  if (s === "PENDING_REVIEW") return 2; // decision step is active
  if (s === "REJECTED") return 3;
  return 4;
}

export default function RefundDetails() {
  const { id } = useParams();
  const { data: r, loading, error, reload } = useFetch(() => api.get<Refund>(`/api/refunds/${id}`).then((x) => x.data), [id]);
  const done = r ? progress(r.status) : 0;

  return (
    <>
      <Link to="/" className="mb-3 inline-block text-sm font-semibold text-brand-700 underline">Dashboard</Link>
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={4} /> : r && (
        <>
          <PageHeader title={`Refund #${r.id}`} subtitle={r.item_name ?? undefined} actions={<Badge value={r.status} />} />
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="card p-5 lg:col-span-2">
              <KeyValue items={[
                ["Amount", <strong>{inr(r.amount)}</strong>],
                ["Order", <Link className="font-semibold text-brand-700 underline" to={`/orders/${r.order_id}`}>{orderRef(r.order_id)}</Link>],
                ["Requested on", fmtDate(r.created_at)],
                ["Last updated", fmtDate(r.updated_at)],
                ["Reason", r.reason],
                ["Reference", r.transaction_ref ?? "Issued once approved"],
              ]} />
              {r.status === "PENDING_REVIEW" && <p className="mt-4 rounded-md bg-saffron-50 px-3 py-2 text-sm text-saffron-700">Refunds above ₹5,000 are reviewed by a support specialist. No money has moved yet.</p>}
              {r.status === "REJECTED" && <p className="mt-4 rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-900">This request was not approved. See the ticket for details.</p>}
              {r.ticket_id && <Link className="btn-secondary mt-4" to={`/tickets/${r.ticket_id}`}>Open ticket conversation</Link>}
            </div>
            <ol className="card space-y-4 p-5">
              {steps.map((s, i) => {
                const rejected = r.status === "REJECTED" && i === 3;
                const complete = i < done && !rejected;
                return (
                  <li key={s.key} className="flex gap-3">
                    <span className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${rejected ? "bg-rose-700 text-white" : complete ? "bg-brand-600 text-white" : i === done ? "bg-saffron-50 text-saffron-700 ring-2 ring-orange-300" : "bg-paper text-ink-300"}`}>{rejected ? "x" : complete ? "✓" : i + 1}</span>
                    <div><p className="text-sm font-semibold">{rejected ? "Not approved" : s.title}</p><p className="text-xs text-ink-500">{rejected ? "The request was declined." : s.text}</p></div>
                  </li>
                );
              })}
            </ol>
          </div>
        </>
      )}
    </>
  );
}
