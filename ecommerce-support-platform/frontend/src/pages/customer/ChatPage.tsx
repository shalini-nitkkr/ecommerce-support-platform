// import { useState } from "react";
// import { Link, useNavigate, useParams } from "react-router-dom";
// import ChatWindow from "../../components/ChatWindow";
// import { Badge, EmptyState, ErrorState, PageHeader, Skeleton } from "../../components/ui";
// import { useToast } from "../../context/ToastContext";
// import { useFetch } from "../../hooks/useFetch";
// import { api, toProblem } from "../../services/api";
// import type { Page, Ticket, TicketDetail } from "../../types";
// import { fmtDate } from "../../utils/format";

// export default function ChatPage() {
//   const { id } = useParams();
//   return id ? <Conversation id={id} /> : <ChatHub />;
// }

// /** Lists previous conversations and starts a new one. */
// function ChatHub() {
//   const navigate = useNavigate();
//   const toast = useToast();
//   const [busy, setBusy] = useState(false);
//   const { data, loading, error, reload } = useFetch(() => api.get<Page<Ticket>>("/api/tickets", { params: { page_size: 20 } }).then((r) => r.data));

//   async function start() {
//     setBusy(true);
//     try {
//       const { data: t } = await api.post<Ticket>("/api/tickets", { category: "OTHER", subject: "Chat with support assistant", description: "Hi, I need some help." });
//       navigate(`/chat/${t.id}`);
//     } catch (e) {
//       toast("error", toProblem(e).message);
//       setBusy(false);
//     }
//   }

//   return (
//     <>
//       <PageHeader title="AI chat" subtitle="Ask about an order, our return policy, or request a refund. Past conversations are saved."
//         actions={<button className="btn-primary" onClick={start} disabled={busy}>{busy ? "Starting..." : "New conversation"}</button>} />
//       {error && <ErrorState message={error} onRetry={reload} />}
//       {loading ? <Skeleton rows={4} /> : data && (data.items.length === 0
//         ? <EmptyState title="No conversations yet" text="Start one and the assistant will help right away." />
//         : (
//           <ul className="card divide-y divide-paper-line">
//             {data.items.map((t) => (
//               <li key={t.id}><Link to={`/chat/${t.id}`} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-paper">
//                 <span className="min-w-0"><span className="block truncate font-semibold">{t.subject}</span><span className="text-xs text-ink-500">Updated {fmtDate(t.updated_at)}</span></span>
//                 <Badge value={t.status} /></Link></li>
//             ))}
//           </ul>
//         ))}
//     </>
//   );
// }

// function Conversation({ id }: { id: string }) {
//   const { data: t, loading, error, reload, setData } = useFetch(() => api.get<TicketDetail>(`/api/tickets/${id}`).then((r) => r.data), [id]);
//   return (
//     <>
//       <Link to="/chat" className="mb-3 inline-block text-sm font-semibold text-brand-700 underline">All conversations</Link>
//       {error && <ErrorState message={error} onRetry={reload} />}
//       {loading ? <Skeleton rows={4} /> : t && (
//         <>
//           <PageHeader title={t.subject} subtitle={`Ticket #${t.id}`} actions={<Badge value={t.status} />} />
//           <ChatWindow ticketId={t.id} initialMessages={t.messages} closed={t.status === "CLOSED"}
//             onStatus={(s) => setData({ ...t, status: s })} />
//           <p className="mt-3 text-sm text-ink-500">Refund decisions come from our system, not the assistant. Anything over ₹5,000 is reviewed by a person. <Link className="underline" to={`/tickets/${t.id}`}>View ticket details</Link></p>
//         </>
//       )}
//     </>
//   );
// }
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import ChatWindow from "../../components/ChatWindow";
import { Badge, EmptyState, ErrorState, PageHeader, Skeleton } from "../../components/ui";
import { useToast } from "../../context/ToastContext";
import { useFetch } from "../../hooks/useFetch";
import { api, toProblem } from "../../services/api";
import type { Page, Ticket, TicketDetail } from "../../types";
import { fmtDate } from "../../utils/format";

export default function ChatPage() {
  const { id } = useParams();
  return id ? <Conversation id={id} /> : <OpenLatestChat />;
}

/** "AI chat" in the sidebar: jump straight into the latest open conversation (or start one). */
function OpenLatestChat() {
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const { data } = await api.get<Page<Ticket>>("/api/tickets", { params: { page_size: 20 } });
        const latest = data.items.find((t) => t.status !== "CLOSED");
        const id = latest
          ? latest.id
          : (await api.post<Ticket>("/api/tickets", { category: "OTHER", subject: "Chat with support assistant", description: "Hi, I need some help." })).data.id;
        if (!cancelled) navigate(`/chat/${id}`, { replace: true });
      } catch (e) {
        if (!cancelled) setError(toProblem(e).message);
      }
    })();
    return () => { cancelled = true; };
  }, [navigate, attempt]);

  if (error) return <ErrorState message={error} onRetry={() => { setError(null); setAttempt((a) => a + 1); }} />;
  return <Skeleton rows={3} />;
}

/** Lists previous conversations and starts a new one. */
export function ChatHub() {
  const navigate = useNavigate();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const { data, loading, error, reload } = useFetch(() => api.get<Page<Ticket>>("/api/tickets", { params: { page_size: 20 } }).then((r) => r.data));

  async function start() {
    setBusy(true);
    try {
      const { data: t } = await api.post<Ticket>("/api/tickets", { category: "OTHER", subject: "Chat with support assistant", description: "Hi, I need some help." });
      navigate(`/chat/${t.id}`);
    } catch (e) {
      toast("error", toProblem(e).message);
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title="AI chat" subtitle="Ask about an order, our return policy, or request a refund. Past conversations are saved."
        actions={<button className="btn-primary" onClick={start} disabled={busy}>{busy ? "Starting..." : "New conversation"}</button>} />
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={4} /> : data && (data.items.length === 0
        ? <EmptyState title="No conversations yet" text="Start one and the assistant will help right away." />
        : (
          <ul className="card divide-y divide-paper-line">
            {data.items.map((t) => (
              <li key={t.id}><Link to={`/chat/${t.id}`} className="flex items-center justify-between gap-3 px-4 py-3 hover:bg-paper">
                <span className="min-w-0"><span className="block truncate font-semibold">{t.subject}</span><span className="text-xs text-ink-500">Updated {fmtDate(t.updated_at)}</span></span>
                <Badge value={t.status} /></Link></li>
            ))}
          </ul>
        ))}
    </>
  );
}

function Conversation({ id }: { id: string }) {
  const { data: t, loading, error, reload, setData } = useFetch(() => api.get<TicketDetail>(`/api/tickets/${id}`).then((r) => r.data), [id]);
  return (
    <>
      <Link to="/chat/history" className="mb-3 inline-block text-sm font-semibold text-brand-700 underline">All conversations</Link>
      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? <Skeleton rows={4} /> : t && (
        <>
          <PageHeader title={t.subject} subtitle={`Ticket #${t.id}`} actions={<Badge value={t.status} />} />
          <ChatWindow ticketId={t.id} initialMessages={t.messages} closed={t.status === "CLOSED"}
            onStatus={(s) => setData({ ...t, status: s })} />
          <p className="mt-3 text-sm text-ink-500">Refund decisions come from our system, not the assistant. Anything over ₹5,000 is reviewed by a person. <Link className="underline" to={`/tickets/${t.id}`}>View ticket details</Link></p>
        </>
      )}
    </>
  );
}