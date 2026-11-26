import { Link } from "react-router-dom";
import { Badge, ErrorState, PageHeader, Skeleton, Stat } from "../../components/ui";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { Dashboard } from "../../types";
import { fmtDate } from "../../utils/format";

export default function AdminDashboard() {
  const { data: d, loading, error, reload } = useFetch(() => api.get<Dashboard>("/api/admin/dashboard").then((r) => r.data));
  return (
    <>
      <PageHeader title="Support overview" subtitle="Where tickets and refund requests stand right now." />
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={4} /> : d && (
        <div className="space-y-8">
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <Stat title="Total tickets" value={d.total_tickets} />
            <Stat title="Open" value={d.open_tickets} />
            <Stat title="Pending customer" value={d.pending_tickets} />
            <Stat title="Escalated" value={d.escalated_tickets} tone={d.escalated_tickets ? "warn" : "default"} />
            <Stat title="Refund requests" value={d.refund_requests} />
            <Stat title="Approved refunds" value={d.approved_refunds} />
            <Stat title="Rejected refunds" value={d.rejected_refunds} />
            <Stat title="Awaiting review" value={d.pending_refunds} tone={d.pending_refunds ? "warn" : "default"} />
          </div>
          <section>
            <div className="mb-3 flex items-center justify-between"><h2 className="font-bold">Recently updated</h2><Link className="text-sm font-semibold text-brand-700 underline" to="/admin/tickets">All tickets</Link></div>
            <div className="card overflow-x-auto">
              <table className="w-full min-w-[560px]"><tbody className="divide-y divide-paper-line">
                {d.recent_tickets.map((t) => (
                  <tr key={t.id} className="hover:bg-paper">
                    <td className="td"><Link className="font-semibold text-brand-700 underline" to={`/admin/tickets/${t.id}`}>#{t.id} {t.subject}</Link></td>
                    <td className="td">{t.customer_name}</td><td className="td"><Badge value={t.priority} /></td><td className="td"><Badge value={t.status} /></td><td className="td">{fmtDate(t.updated_at)}</td>
                  </tr>
                ))}
              </tbody></table>
            </div>
          </section>
        </div>
      )}
    </>
  );
}
