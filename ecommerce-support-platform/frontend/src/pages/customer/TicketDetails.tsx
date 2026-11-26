import { Link, useParams } from "react-router-dom";
import ChatWindow from "../../components/ChatWindow";
import { Badge, ErrorState, KeyValue, PageHeader, Skeleton } from "../../components/ui";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { TicketDetail } from "../../types";
import { fmtDate, inr, label, orderRef } from "../../utils/format";

export default function TicketDetails() {
  const { id } = useParams();
  const { data: t, loading, error, reload } = useFetch(() => api.get<TicketDetail>(`/api/tickets/${id}`).then((r) => r.data), [id]);

  return (
    <>
      <Link to="/tickets" className="mb-3 inline-block text-sm font-semibold text-brand-700 underline">All tickets</Link>
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={4} /> : t && (
        <>
          <PageHeader title={`#${t.id} ${t.subject}`} actions={<Badge value={t.status} />} />
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="lg:col-span-2">
              <h2 className="mb-2 font-bold">Conversation</h2>
              <ChatWindow ticketId={t.id} initialMessages={t.messages} closed={t.status === "CLOSED"} onChanged={reload} />
            </div>
            <aside className="space-y-4">
              <div className="card p-4">
                <KeyValue items={[["Category", label(t.category)], ["Status", <Badge value={t.status} />], ["Opened", fmtDate(t.created_at)]]} />
                {t.escalated && <p className="mt-3 rounded-md bg-saffron-50 px-3 py-2 text-sm text-saffron-700">A support specialist is reviewing this case.</p>}
              </div>
              {t.order && (
                <div className="card p-4">
                  <h3 className="mb-2 font-bold">Order</h3>
                  <Link to={`/orders/${t.order.id}`} className="text-sm font-semibold text-brand-700 underline">{orderRef(t.order.id)} - {t.order.item_name}</Link>
                  <p className="mt-1 text-sm text-ink-500">{inr(t.order.total_amount)} - <Badge value={t.order.status} /></p>
                </div>
              )}
              <div className="card p-4">
                <h3 className="mb-2 font-bold">Refunds</h3>
                {t.refunds.length ? (
                  <ul className="space-y-2">
                    {t.refunds.map((r) => (
                      <li key={r.id}><Link to={`/refunds/${r.id}`} className="flex items-center justify-between rounded-md border border-paper-line p-2.5 hover:border-brand-600">
                        <span className="text-sm font-semibold">{inr(r.amount)}</span><Badge value={r.status} /></Link></li>
                    ))}
                  </ul>
                ) : <p className="text-sm text-ink-500">No refund requested on this ticket.</p>}
              </div>
            </aside>
          </div>
        </>
      )}
    </>
  );
}
