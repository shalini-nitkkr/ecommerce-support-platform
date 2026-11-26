import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Badge, EmptyState, ErrorState, PageHeader, Pagination, Skeleton } from "../../components/ui";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { Page, Ticket } from "../../types";
import { fmtDate, label } from "../../utils/format";

const STATUSES = ["OPEN", "PENDING", "ESCALATED", "RESOLVED", "CLOSED"];
const PRIORITIES = ["LOW", "MEDIUM", "HIGH", "URGENT"];
const CATEGORIES = ["ORDER", "REFUND", "DELIVERY", "PAYMENT", "PRODUCT", "ACCOUNT", "OTHER"];

export default function AdminTickets() {
  const [q, setQ] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [category, setCategory] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => { const t = setTimeout(() => { setSearch(q); setPage(1); }, 300); return () => clearTimeout(t); }, [q]);

  const { data, loading, error, reload } = useFetch(() => api.get<Page<Ticket>>("/api/admin/tickets", {
    params: { q: search || undefined, status: status || undefined, priority: priority || undefined, category: category || undefined, page, page_size: 10 },
  }).then((r) => r.data), [search, status, priority, category, page]);

  const select = (value: string, set: (v: string) => void, options: string[], name: string) => (
    <select aria-label={name} className="input sm:w-auto" value={value} onChange={(e) => { set(e.target.value); setPage(1); }}>
      <option value="">{name}: all</option>{options.map((o) => <option key={o} value={o}>{label(o)}</option>)}
    </select>
  );

  return (
    <>
      <PageHeader title="Tickets" subtitle="Search by subject, customer name, email or ticket number." />
      <div className="mb-4 flex flex-col gap-2 sm:flex-row sm:flex-wrap">
        <input aria-label="Search tickets" className="input sm:max-w-xs" placeholder="Search tickets..." value={q} onChange={(e) => setQ(e.target.value)} />
        {select(status, setStatus, STATUSES, "Status")}{select(priority, setPriority, PRIORITIES, "Priority")}{select(category, setCategory, CATEGORIES, "Category")}
      </div>
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={6} /> : data && (data.items.length === 0 ? <EmptyState title="No tickets match" text="Try clearing a filter or searching for something else." /> : (
        <>
          <div className="card overflow-x-auto">
            <table className="w-full min-w-[760px]">
              <thead className="border-b border-paper-line"><tr><th className="th">Ticket</th><th className="th">Customer</th><th className="th">Category</th><th className="th">Priority</th><th className="th">Status</th><th className="th">Updated</th></tr></thead>
              <tbody className="divide-y divide-paper-line">
                {data.items.map((t) => (
                  <tr key={t.id} className="hover:bg-paper">
                    <td className="td"><Link className="font-semibold text-brand-700 underline" to={`/admin/tickets/${t.id}`}>#{t.id} {t.subject}</Link></td>
                    <td className="td">{t.customer_name}<span className="block text-xs text-ink-500">{t.customer_email}</span></td>
                    <td className="td">{label(t.category)}</td><td className="td"><Badge value={t.priority} /></td><td className="td"><Badge value={t.status} /></td><td className="td">{fmtDate(t.updated_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={data.page} pageSize={data.page_size} total={data.total} onChange={setPage} />
        </>
      ))}
    </>
  );
}
