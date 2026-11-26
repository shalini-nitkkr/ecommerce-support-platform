import { Link, useParams } from "react-router-dom";
import { Badge, ErrorState, KeyValue, PageHeader, Skeleton } from "../../components/ui";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { Order, Refund } from "../../types";
import { fmtDate, inr, label, orderRef } from "../../utils/format";

export default function OrderDetails() {
  const { id } = useParams();
  const order = useFetch(() => api.get<Order>(`/api/orders/${id}`).then((r) => r.data), [id]);
  const refunds = useFetch(() => api.get<Refund[]>(`/api/orders/${id}/refunds`).then((r) => r.data), [id]);
  const o = order.data;

  return (
    <>
      <Link to="/orders" className="mb-3 inline-block text-sm font-semibold text-brand-700 underline">All orders</Link>
      {order.error && <ErrorState message={order.error} onRetry={order.reload} />}
      {order.loading ? <Skeleton rows={4} /> : o && (
        <>
          <PageHeader title={`${orderRef(o.id)} - ${o.item_name}`}
            actions={<Link className="btn-primary" to="/tickets/new" state={{ orderId: o.id }}>Get help with this order</Link>} />
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="card space-y-5 p-5 lg:col-span-2">
              <KeyValue items={[
                ["Status", <Badge value={o.status} />],
                ["Category", label(o.category)],
                ["Item price", inr(o.item_price)],
                ["Total paid", <strong>{inr(o.total_amount)}</strong>],
                ["Delivered on", fmtDate(o.delivery_date)],
                ["Return window", o.return_window_days ? `${o.return_window_days} days (until ${fmtDate(o.return_window_ends)})` : "Non-returnable"],
              ]} />
              {o.details && <p className="text-sm text-ink-700">{o.details}</p>}
              <p className={`rounded-md px-3 py-2 text-sm ${o.refundable ? "bg-brand-50 text-brand-700" : "bg-paper text-ink-700"}`}>
                {o.refundable ? "This order can currently be returned. Ask the assistant to start a refund."
                  : o.refund_status ? "A refund already exists for this order."
                  : "This order isn't eligible for a refund right now (not delivered, or the return window has closed)."}
              </p>
              {o.refundable && <Link to="/chat" className="btn-secondary">Request refund in chat</Link>}
            </div>
            <div className="card p-5">
              <h2 className="mb-3 font-bold">Refund progress</h2>
              {refunds.loading ? <Skeleton rows={1} /> : refunds.error ? <ErrorState message={refunds.error} onRetry={refunds.reload} /> :
                refunds.data?.length ? (
                  <ul className="space-y-3">
                    {refunds.data.map((r) => (
                      <li key={r.id}><Link to={`/refunds/${r.id}`} className="block rounded-md border border-paper-line p-3 hover:border-brand-600">
                        <div className="flex items-center justify-between"><span className="font-semibold">{inr(r.amount)}</span><Badge value={r.status} /></div>
                        <p className="mt-1 text-xs text-ink-500">Requested {fmtDate(r.created_at)}</p></Link></li>
                    ))}
                  </ul>
                ) : <p className="text-sm text-ink-500">No refund has been requested for this order.</p>}
            </div>
          </div>
        </>
      )}
    </>
  );
}
