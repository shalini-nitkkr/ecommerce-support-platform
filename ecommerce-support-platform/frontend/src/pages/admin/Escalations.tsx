import { useState } from "react";
import { Link } from "react-router-dom";
import EscalationDecision from "../../components/EscalationDecision";
import { Badge, EmptyState, ErrorState, PageHeader, Skeleton } from "../../components/ui";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { Decision, Escalation } from "../../types";
import { fmtDate, inr } from "../../utils/format";

export default function Escalations() {
  const [filter, setFilter] = useState("PENDING");
  const { data, loading, error, reload } = useFetch(() => api.get<Escalation[]>("/api/escalations", { params: { decision: filter || undefined } }).then((r) => r.data), [filter]);
  const [sel, setSel] = useState<{ esc: Escalation; choice: Exclude<Decision, "PENDING"> } | null>(null);

  return (
    <>
      <PageHeader title="Escalations" subtitle="Cases the assistant handed to a person, including every refund above ₹5,000."
        actions={<select aria-label="Filter by decision" className="input w-auto" value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="PENDING">Waiting for decision</option><option value="MORE_INFO_REQUESTED">Info requested</option><option value="APPROVED">Approved</option><option value="REJECTED">Rejected</option><option value="">All</option></select>} />
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={4} /> : data && (data.length === 0 ? <EmptyState title="Nothing to review" text="New escalations will appear here." /> : (
        <ul className="space-y-3">
          {data.map((e) => (
            <li key={e.id} className="card p-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div><p className="font-semibold">Case #{e.id} - {e.customer_name}</p>
                  <Link className="text-sm text-brand-700 underline" to={`/admin/tickets/${e.ticket_id}`}>#{e.ticket_id} {e.ticket_subject}</Link></div>
                <div className="flex gap-2"><Badge value={e.priority} /><Badge value={e.decision} /></div>
              </div>
              <p className="mt-2 text-sm">{e.summary}</p>
              <p className="mt-1 text-xs text-ink-500">{e.reason} - raised {fmtDate(e.created_at)}{e.refund_amount != null ? ` - refund ${inr(e.refund_amount)}` : ""}</p>
              {(e.decision === "PENDING" || e.decision === "MORE_INFO_REQUESTED") && (
                <div className="mt-3 flex flex-wrap gap-2">
                  {e.refund_id && <button className="btn-primary" onClick={() => setSel({ esc: e, choice: "APPROVED" })}>Approve</button>}
                  {e.refund_id && <button className="btn-danger" onClick={() => setSel({ esc: e, choice: "REJECTED" })}>Reject</button>}
                  <button className="btn-secondary" onClick={() => setSel({ esc: e, choice: "MORE_INFO_REQUESTED" })}>Request more info</button>
                </div>
              )}
            </li>
          ))}
        </ul>
      ))}
      <EscalationDecision escalation={sel?.esc ?? null} choice={sel?.choice ?? null} onClose={() => setSel(null)} onDone={() => { setSel(null); void reload(); }} />
    </>
  );
}
