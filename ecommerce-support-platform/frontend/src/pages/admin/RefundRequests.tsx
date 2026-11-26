import { useState } from "react";
import { Link } from "react-router-dom";
import { Badge, EmptyState, ErrorState, PageHeader, Pagination, Skeleton } from "../../components/ui";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { Page, Refund } from "../../types";
import { fmtDate, inr, orderRef } from "../../utils/format";

export default function RefundRequests() {
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const { data, loading, error, reload } = useFetch(() => api.get<Page<Refund>>("/api/admin/refunds", { params: { status: status || undefined, page, page_size: 10 } }).then((r) => r.data), [status, page]);
  return (
    <>
      <PageHeader title="Refund requests" subtitle="Decisions on high-value refunds are made from the Escalations page."
        actions={<select aria-label="Filter by status" className="input w-auto" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
          <option value="">All statuses</option><option value="PENDING_REVIEW">Pending review</option><option value="PROCESSED">Processed</option><option value="APPROVED">Approved</option><option value="REJECTED">Rejected</option></select>} />
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={5} /> : data && (data.items.length === 0 ? <EmptyState title="No refunds" /> : (
        <>
          <div className="card overflow-x-auto"><table className="w-full min-w-[680px]">
            <thead className="border-b border-paper-line"><tr><th className="th">Refund</th><th className="th">Customer</th><th className="th">Order</th><th className="th text-right">Amount</th><th className="th">Status</th><th className="th">Requested</th></tr></thead>
            <tbody className="divide-y divide-paper-line">{data.items.map((r) => (
              <tr key={r.id} className="hover:bg-paper"><td className="td">{r.ticket_id ? <Link className="font-semibold text-brand-700 underline" to={`/admin/tickets/${r.ticket_id}`}>#{r.id}</Link> : `#${r.id}`}</td>
                <td className="td">{r.customer_name}</td><td className="td">{orderRef(r.order_id)}<span className="block text-xs text-ink-500">{r.item_name}</span></td>
                <td className="td text-right tabular-nums">{inr(r.amount)}</td><td className="td"><Badge value={r.status} /></td><td className="td">{fmtDate(r.created_at)}</td></tr>))}</tbody>
          </table></div>
          <Pagination page={data.page} pageSize={data.page_size} total={data.total} onChange={setPage} />
        </>
      ))}
    </>
  );
}
