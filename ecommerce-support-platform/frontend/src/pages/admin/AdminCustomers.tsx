import { EmptyState, ErrorState, PageHeader, Skeleton } from "../../components/ui";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { Customer } from "../../types";
import { fmtDate } from "../../utils/format";

export default function AdminCustomers() {
  const { data, loading, error, reload } = useFetch(() => api.get<Customer[]>("/api/admin/customers").then((r) => r.data));
  return (
    <>
      <PageHeader title="Customers" />
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={5} /> : data && (data.length === 0 ? <EmptyState title="No customers yet" /> : (
        <div className="card overflow-x-auto"><table className="w-full min-w-[560px]">
          <thead className="border-b border-paper-line"><tr><th className="th">Name</th><th className="th">Email</th><th className="th text-right">Orders</th><th className="th text-right">Tickets</th><th className="th">Joined</th></tr></thead>
          <tbody className="divide-y divide-paper-line">{data.map((c) => <tr key={c.id}><td className="td font-semibold">{c.name}</td><td className="td">{c.email}</td><td className="td text-right">{c.order_count}</td><td className="td text-right">{c.ticket_count}</td><td className="td">{fmtDate(c.created_at)}</td></tr>)}</tbody>
        </table></div>
      ))}
    </>
  );
}
