import { Badge, EmptyState, ErrorState, PageHeader, Skeleton } from "../../components/ui";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { Order } from "../../types";
import { fmtDate, inr, label, orderRef } from "../../utils/format";

export default function AdminOrders() {
  const { data, loading, error, reload } = useFetch(() => api.get<Order[]>("/api/orders").then((r) => r.data));
  return (
    <>
      <PageHeader title="Orders" subtitle="All customer orders, read-only." />
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={6} /> : data && (data.length === 0 ? <EmptyState title="No orders" /> : (
        <div className="card overflow-x-auto"><table className="w-full min-w-[760px]">
          <thead className="border-b border-paper-line"><tr><th className="th">Order</th><th className="th">Customer</th><th className="th">Item</th><th className="th">Status</th><th className="th">Delivered</th><th className="th text-right">Total</th><th className="th">Refund</th></tr></thead>
          <tbody className="divide-y divide-paper-line">{data.map((o) => (
            <tr key={o.id}><td className="td font-semibold">{orderRef(o.id)}</td><td className="td">{o.customer_name}</td><td className="td">{o.item_name}<span className="block text-xs text-ink-500">{label(o.category)}</span></td>
              <td className="td"><Badge value={o.status} /></td><td className="td">{fmtDate(o.delivery_date)}</td><td className="td text-right tabular-nums">{inr(o.total_amount)}</td>
              <td className="td">{o.refund_status ? <Badge value={o.refund_status} /> : "-"}</td></tr>))}</tbody>
        </table></div>
      ))}
    </>
  );
}
