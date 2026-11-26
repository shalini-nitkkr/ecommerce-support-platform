import { Link } from "react-router-dom";
import { Badge, EmptyState, ErrorState, PageHeader, Skeleton, Stat } from "../../components/ui";
import { useAuth } from "../../context/AuthContext";
import { useFetch } from "../../hooks/useFetch";
import { api } from "../../services/api";
import type { Order, Page, Refund, Ticket } from "../../types";
import { fmtDate, inr, orderRef } from "../../utils/format";

export default function Dashboard() {
  const { user } = useAuth();
  const orders = useFetch(() => api.get<Order[]>("/api/orders").then((r) => r.data));
  const tickets = useFetch(() => api.get<Page<Ticket>>("/api/tickets", { params: { page_size: 50 } }).then((r) => r.data));
  const refunds = useFetch(() => api.get<Page<Refund>>("/api/refunds").then((r) => r.data));

  const loading = orders.loading || tickets.loading || refunds.loading;
  const error = orders.error || tickets.error || refunds.error;
  const openTickets = tickets.data?.items.filter((t) => !["RESOLVED", "CLOSED"].includes(t.status)) ?? [];
  const reload = () => { void orders.reload(); void tickets.reload(); void refunds.reload(); };

  return (
    <>
      <PageHeader title={`Hello, ${user?.name.split(" ")[0]}`} subtitle="Here's where your orders, tickets and refunds stand."
        actions={<div className="flex gap-2"><Link className="btn-primary" to="/chat">Chat with assistant</Link><Link className="btn-secondary" to="/tickets/new">New ticket</Link></div>} />
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={4} /> : !error && (
        <div className="space-y-8">
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat title="Orders" value={orders.data?.length ?? 0} />
            <Stat title="Open tickets" value={openTickets.length} />
            <Stat title="Refunds in review" value={refunds.data?.items.filter((r) => r.status === "PENDING_REVIEW").length ?? 0} tone="warn" />
            <Stat title="Refunds completed" value={refunds.data?.items.filter((r) => ["APPROVED", "PROCESSED"].includes(r.status)).length ?? 0} />
          </div>

          <section>
            <div className="mb-3 flex items-center justify-between"><h2 className="font-bold">Recent orders</h2><Link to="/orders" className="text-sm font-semibold text-brand-700 underline">All orders</Link></div>
            {orders.data?.length ? (
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {orders.data.slice(0, 3).map((o) => (
                  <Link key={o.id} to={`/orders/${o.id}`} className="card block p-4 hover:border-brand-600">
                    <div className="flex items-start justify-between gap-2"><p className="font-semibold">{o.item_name}</p><Badge value={o.status} /></div>
                    <p className="mt-1 text-xs text-ink-500">{orderRef(o.id)} - {inr(o.total_amount)}</p>
                  </Link>
                ))}
              </div>
            ) : <EmptyState title="No orders yet" text="Orders you place will show up here." />}
          </section>

          <div className="grid gap-8 lg:grid-cols-2">
            <section>
              <div className="mb-3 flex items-center justify-between"><h2 className="font-bold">Open tickets</h2><Link to="/tickets" className="text-sm font-semibold text-brand-700 underline">All tickets</Link></div>
              {openTickets.length ? (
                <ul className="card divide-y divide-paper-line">
                  {openTickets.slice(0, 5).map((t) => (
                    <li key={t.id}><Link to={`/tickets/${t.id}`} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-paper">
                      <span className="min-w-0 truncate text-sm font-semibold">{t.subject}</span><Badge value={t.status} /></Link></li>
                  ))}
                </ul>
              ) : <EmptyState title="No open tickets" text="Need help? Start a chat or raise a ticket." action={<Link className="btn-primary" to="/tickets/new">Create ticket</Link>} />}
            </section>
            <section>
              <h2 className="mb-3 font-bold">Refund status</h2>
              {refunds.data?.items.length ? (
                <ul className="card divide-y divide-paper-line">
                  {refunds.data.items.slice(0, 5).map((r) => (
                    <li key={r.id}><Link to={`/refunds/${r.id}`} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-paper">
                      <span className="min-w-0 text-sm"><span className="block truncate font-semibold">{r.item_name}</span><span className="text-xs text-ink-500">{inr(r.amount)} - {fmtDate(r.created_at)}</span></span>
                      <Badge value={r.status} /></Link></li>
                  ))}
                </ul>
              ) : <EmptyState title="No refund requests" text="Refunds you request will be tracked here." />}
            </section>
          </div>
        </div>
      )}
    </>
  );
}
