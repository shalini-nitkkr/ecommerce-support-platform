import { useState } from "react";
import { useToast } from "../context/ToastContext";
import { api, toProblem } from "../services/api";
import type { Decision, Escalation } from "../types";
import { inr } from "../utils/format";
import { Field, Modal } from "./ui";

type Choice = Exclude<Decision, "PENDING">;
const copy: Record<Choice, { title: string; cta: string; cls: string }> = {
  APPROVED: { title: "Approve", cta: "Approve refund", cls: "btn-primary" },
  REJECTED: { title: "Reject", cta: "Reject refund", cls: "btn-danger" },
  MORE_INFO_REQUESTED: { title: "Request more information", cta: "Send request", cls: "btn-primary" },
};

interface Props { escalation: Escalation | null; choice: Choice | null; onClose: () => void; onDone: () => void }

/** Confirmation dialog for refund decisions. The backend re-validates everything. */
export default function EscalationDecision({ escalation, choice, onClose, onDone }: Props) {
  const toast = useToast();
  const [note, setNote] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (!escalation || !choice) return null;
  const c = copy[choice];
  const needsMsg = choice === "MORE_INFO_REQUESTED";

  async function submit() {
    setBusy(true);
    setError(null);
    try {
      await api.patch(`/api/escalations/${escalation!.id}`, {
        decision: choice, internal_note: note || null, message_to_customer: needsMsg ? msg : null,
      });
      toast("success", choice === "APPROVED" ? "Refund approved." : choice === "REJECTED" ? "Refund rejected." : "Request sent to customer.");
      setNote(""); setMsg("");
      onDone();
    } catch (e) {
      setError(toProblem(e).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal open title={`${c.title} - case #${escalation.id}`} onClose={onClose}>
      <p className="mb-4 text-sm text-ink-700">{escalation.summary}</p>
      {escalation.refund_amount != null && <p className="mb-4 text-sm font-semibold">Refund amount: {inr(escalation.refund_amount)}</p>}
      <div className="space-y-4">
        {needsMsg && <Field id="msg" label="Message to customer"><textarea id="msg" className="input min-h-24" value={msg} maxLength={1000} onChange={(e) => setMsg(e.target.value)} placeholder="What do you need from them?" /></Field>}
        <Field id="note" label="Internal note (staff only)"><textarea id="note" className="input min-h-20" value={note} maxLength={2000} onChange={(e) => setNote(e.target.value)} /></Field>
        {error && <p role="alert" className="text-sm text-rose-700">{error}</p>}
        <div className="flex justify-end gap-2">
          <button className="btn-secondary" onClick={onClose} disabled={busy}>Cancel</button>
          <button className={c.cls} onClick={submit} disabled={busy || (needsMsg && !msg.trim())}>{busy ? "Saving..." : c.cta}</button>
        </div>
      </div>
    </Modal>
  );
}
