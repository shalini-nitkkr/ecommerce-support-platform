// import { useEffect, useRef, useState, type FormEvent } from "react";
// import { api, toProblem } from "../services/api";
// import type { ChatResult, Message, ToolTrace, TicketStatus } from "../types";
// import { fmtTime } from "../utils/format";
// import { ErrorState, Spinner } from "./ui";

// const TOOL_LABELS: Record<string, string> = {
//   get_order_details: "Order lookup",
//   search_return_policy: "Policy search",
//   process_refund: "Refund check",
//   escalate_to_human: "Escalation",
// };

// const bubble: Record<Message["sender_type"], string> = {
//   CUSTOMER: "ml-auto bg-brand-600 text-white",
//   AI_AGENT: "mr-auto bg-white border border-paper-line",
//   SUPPORT_AGENT: "mr-auto bg-saffron-50 border border-orange-200",
// };
// const who: Record<Message["sender_type"], string> = { CUSTOMER: "You", AI_AGENT: "AI assistant", SUPPORT_AGENT: "Support team" };

// interface Props {
//   ticketId: number;
//   initialMessages: Message[];
//   closed?: boolean;
//   onStatus?: (s: TicketStatus) => void;
//   onChanged?: () => void;
// }

// export default function ChatWindow({ ticketId, initialMessages, closed, onStatus, onChanged }: Props) {
//   const [messages, setMessages] = useState<Message[]>(initialMessages);
//   const [text, setText] = useState("");
//   const [sending, setSending] = useState(false);
//   const [error, setError] = useState<string | null>(null);
//   const [actions, setActions] = useState<ToolTrace[]>([]);
//   const [policy, setPolicy] = useState<string | null>(null);
//   const [mode, setMode] = useState<string | null>(null);
//   const endRef = useRef<HTMLDivElement>(null);

//   useEffect(() => setMessages(initialMessages), [initialMessages]);
//   useEffect(() => endRef.current?.scrollIntoView({ behavior: "smooth" }), [messages, sending]);

//   async function send(e?: FormEvent) {
//     e?.preventDefault();
//     const content = text.trim();
//     if (!content || sending) return;
//     setSending(true);
//     setError(null);
//     // Optimistic bubble for the customer's own message.
//     const temp: Message = { id: -Date.now(), ticket_id: ticketId, sender_type: "CUSTOMER", content, created_at: new Date().toISOString() };
//     setMessages((m) => [...m, temp]);
//     setText("");
//     try {
//       const { data } = await api.post<ChatResult>(`/api/tickets/${ticketId}/chat`, { message: content });
//       setMessages((m) => [...m.filter((x) => x.id !== temp.id), data.customer_message, data.ai_message]);
//       setActions(data.actions);
//       setPolicy(data.policy_excerpt);
//       setMode(data.ai_mode);
//       onStatus?.(data.ticket_status);
//       onChanged?.();
//     } catch (err) {
//       setMessages((m) => m.filter((x) => x.id !== temp.id));
//       setText(content); // give the text back so nothing is lost
//       setError(toProblem(err).message);
//     } finally {
//       setSending(false);
//     }
//   }

//   return (
//     <div className="card flex h-[70vh] min-h-[420px] flex-col">
//       <div className="flex-1 space-y-3 overflow-y-auto p-4" aria-live="polite">
//         {messages.length === 0 && <p className="py-10 text-center text-sm text-ink-500">Say hello - ask about an order, our return policy, or request a refund.</p>}
//         {messages.map((m) => (
//           <div key={m.id} className={`max-w-[85%] rounded-lg px-3.5 py-2.5 sm:max-w-[75%] ${bubble[m.sender_type]}`}>
//             <p className={`mb-0.5 text-xs font-semibold ${m.sender_type === "CUSTOMER" ? "text-brand-100" : "text-ink-500"}`}>{who[m.sender_type]}</p>
//             {/* Plain text only: React escapes it, so user content can never inject markup. */}
//             <p className="whitespace-pre-wrap break-words text-sm">{m.content}</p>
//             <p className={`mt-1 text-right text-[11px] ${m.sender_type === "CUSTOMER" ? "text-brand-100" : "text-ink-300"}`}>{fmtTime(m.created_at)}</p>
//           </div>
//         ))}
//         {sending && (
//           <div className="mr-auto flex items-center gap-2 rounded-lg border border-paper-line bg-white px-3.5 py-2.5 text-sm text-ink-500">
//             <Spinner className="h-4 w-4" /> Assistant is checking...
//           </div>
//         )}
//         <div ref={endRef} />
//       </div>

//       {(actions.length > 0 || policy) && (
//         <div className="border-t border-paper-line bg-paper px-4 py-2 text-xs text-ink-700">
//           {actions.length > 0 && (
//             <p className="flex flex-wrap items-center gap-1.5">
//               <span className="font-semibold">Last reply used:</span>
//               {actions.map((a, i) => (
//                 <span key={i} className={`rounded px-1.5 py-0.5 ring-1 ring-inset ${a.ok ? "bg-brand-50 ring-brand-100" : "bg-rose-50 ring-rose-200"}`}>
//                   {TOOL_LABELS[a.tool] ?? a.tool}{a.code && a.code !== "OK" ? `: ${a.code}` : ""}
//                 </span>
//               ))}
//               {mode && <span className="ml-auto text-ink-500">{mode === "mock" ? "Offline assistant" : "AI model"}</span>}
//             </p>
//           )}
//           {policy && <p className="mt-1 line-clamp-2 text-ink-500"><span className="font-semibold">Policy retrieved:</span> {policy}</p>}
//         </div>
//       )}

//       {error && <div className="px-4 pt-3"><ErrorState message={error} /></div>}
//       {closed ? (
//         <p className="border-t border-paper-line p-4 text-center text-sm text-ink-500">This ticket is closed. Open a new ticket to continue.</p>
//       ) : (
//         <form onSubmit={send} className="flex gap-2 border-t border-paper-line p-3">
//           <label htmlFor="chat-input" className="sr-only">Message</label>
//           <input id="chat-input" className="input" value={text} maxLength={2000} placeholder="Type your message..." onChange={(e) => setText(e.target.value)} disabled={sending} autoComplete="off" />
//           <button className="btn-primary" disabled={sending || !text.trim()}>Send</button>
//         </form>
//       )}
//     </div>
//   );
// }
import { useEffect, useRef, useState, type FormEvent } from "react";
import { api, toProblem } from "../services/api";
import type { ChatResult, Message, ToolTrace, TicketStatus } from "../types";
import { fmtTime } from "../utils/format";
import { ErrorState, Spinner } from "./ui";

const TOOL_LABELS: Record<string, string> = {
  get_order_details: "Order lookup",
  search_return_policy: "Policy search",
  process_refund: "Refund check",
  escalate_to_human: "Escalation",
};

const bubble: Record<Message["sender_type"], string> = {
  CUSTOMER: "ml-auto bg-brand-600 text-white",
  AI_AGENT: "mr-auto bg-white border border-paper-line",
  SUPPORT_AGENT: "mr-auto bg-saffron-50 border border-orange-200",
};
const who: Record<Message["sender_type"], string> = { CUSTOMER: "You", AI_AGENT: "AI assistant", SUPPORT_AGENT: "Support team" };

interface Props {
  ticketId: number;
  initialMessages: Message[];
  closed?: boolean;
  onStatus?: (s: TicketStatus) => void;
  onChanged?: () => void;
}

export default function ChatWindow({ ticketId, initialMessages, closed, onStatus, onChanged }: Props) {
  const [messages, setMessages] = useState<Message[]>(initialMessages);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [actions, setActions] = useState<ToolTrace[]>([]);
  const [policy, setPolicy] = useState<string | null>(null);
  const [mode, setMode] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMessages(initialMessages);
  }, [initialMessages]);
  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  async function send(e?: FormEvent) {
    e?.preventDefault();
    const content = text.trim();
    if (!content || sending) return;
    setSending(true);
    setError(null);
    // Optimistic bubble for the customer's own message.
    const temp: Message = { id: -Date.now(), ticket_id: ticketId, sender_type: "CUSTOMER", content, created_at: new Date().toISOString() };
    setMessages((m) => [...m, temp]);
    setText("");
    try {
      const { data } = await api.post<ChatResult>(`/api/tickets/${ticketId}/chat`, { message: content });
      setMessages((m) => [...m.filter((x) => x.id !== temp.id), data.customer_message, data.ai_message]);
      setActions(data.actions);
      setPolicy(data.policy_excerpt);
      setMode(data.ai_mode);
      onStatus?.(data.ticket_status);
      onChanged?.();
    } catch (err) {
      setMessages((m) => m.filter((x) => x.id !== temp.id));
      setText(content); // give the text back so nothing is lost
      setError(toProblem(err).message);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="card flex h-[70vh] min-h-[420px] flex-col">
      <div className="flex-1 space-y-3 overflow-y-auto p-4" aria-live="polite">
        {messages.length === 0 && <p className="py-10 text-center text-sm text-ink-500">Say hello - ask about an order, our return policy, or request a refund.</p>}
        {messages.map((m) => (
          <div key={m.id} className={`max-w-[85%] rounded-lg px-3.5 py-2.5 sm:max-w-[75%] ${bubble[m.sender_type]}`}>
            <p className={`mb-0.5 text-xs font-semibold ${m.sender_type === "CUSTOMER" ? "text-brand-100" : "text-ink-500"}`}>{who[m.sender_type]}</p>
            {/* Plain text only: React escapes it, so user content can never inject markup. */}
            <p className="whitespace-pre-wrap break-words text-sm">{m.content}</p>
            <p className={`mt-1 text-right text-[11px] ${m.sender_type === "CUSTOMER" ? "text-brand-100" : "text-ink-300"}`}>{fmtTime(m.created_at)}</p>
          </div>
        ))}
        {sending && (
          <div className="mr-auto flex items-center gap-2 rounded-lg border border-paper-line bg-white px-3.5 py-2.5 text-sm text-ink-500">
            <Spinner className="h-4 w-4" /> Assistant is checking...
          </div>
        )}
        <div ref={endRef} />
      </div>

      {(actions.length > 0 || policy) && (
        <div className="border-t border-paper-line bg-paper px-4 py-2 text-xs text-ink-700">
          {actions.length > 0 && (
            <p className="flex flex-wrap items-center gap-1.5">
              <span className="font-semibold">Last reply used:</span>
              {actions.map((a, i) => (
                <span key={i} className={`rounded px-1.5 py-0.5 ring-1 ring-inset ${a.ok ? "bg-brand-50 ring-brand-100" : "bg-rose-50 ring-rose-200"}`}>
                  {TOOL_LABELS[a.tool] ?? a.tool}{a.code && a.code !== "OK" ? `: ${a.code}` : ""}
                </span>
              ))}
              {mode && <span className="ml-auto text-ink-500">{mode === "mock" ? "Offline assistant" : "AI model"}</span>}
            </p>
          )}
          {policy && <p className="mt-1 line-clamp-2 text-ink-500"><span className="font-semibold">Policy retrieved:</span> {policy}</p>}
        </div>
      )}

      {error && <div className="px-4 pt-3"><ErrorState message={error} /></div>}
      {closed ? (
        <p className="border-t border-paper-line p-4 text-center text-sm text-ink-500">This ticket is closed. Open a new ticket to continue.</p>
      ) : (
        <form onSubmit={send} className="flex gap-2 border-t border-paper-line p-3">
          <label htmlFor="chat-input" className="sr-only">Message</label>
          <input id="chat-input" className="input" value={text} maxLength={2000} placeholder="Type your message..." onChange={(e) => setText(e.target.value)} disabled={sending} autoComplete="off" />
          <button className="btn-primary" disabled={sending || !text.trim()}>Send</button>
        </form>
      )}
    </div>
  );
}