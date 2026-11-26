import { useState } from "react";
import { Link } from "react-router-dom";
import { Badge, EmptyState, ErrorState, PageHeader, Pagination, Skeleton } from "../../components/ui";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { Page, Ticket } from "../../types";
import { fmtDate, label } from "../../utils/format";

export default function Tickets() {
  const [page, setPage] = useState(1);
  const { data, loading, error, reload } = useFetch(
    () => api.get<Page<Ticket>>("/api/tickets", { params: { page, page_size: 10 } }).then((r) => r.data), [page]);
  return (
    <>
      <PageHeader title="Support tickets" subtitle="Every conversation with our team and assistant is kept here."
        actions={<Link className="btn-primary" to="/tickets/new">New ticket</Link>} />
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={5} /> : data && (data.items.length === 0
        ? <EmptyState title="No tickets yet" text="Create a ticket and our assistant will pick it up." action={<Link className="btn-primary" to="/tickets/new">Create ticket</Link>} />
        : (
          <>
            <div className="card overflow-x-auto">
              <table className="w-full min-w-[620px]">
                <thead className="border-b border-paper-line"><tr><th className="th">Ticket</th><th className="th">Category</th><th className="th">Status</th><th className="th">Updated</th></tr></thead>
                <tbody className="divide-y divide-paper-line">
                  {data.items.map((t) => (
                    <tr key={t.id} className="hover:bg-paper">
                      <td className="td"><Link to={`/tickets/${t.id}`} className="font-semibold text-brand-700 underline">#{t.id} {t.subject}</Link></td>
                      <td className="td">{label(t.category)}</td>
                      <td className="td"><Badge value={t.status} /></td>
                      <td className="td">{fmtDate(t.updated_at)}</td>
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
