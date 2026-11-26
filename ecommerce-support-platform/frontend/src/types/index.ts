export type Role = "CUSTOMER" | "SUPPORT_AGENT" | "ADMIN";
export type TicketStatus = "OPEN" | "PENDING" | "ESCALATED" | "RESOLVED" | "CLOSED";
export type Priority = "LOW" | "MEDIUM" | "HIGH" | "URGENT";
export type RefundStatus = "PENDING_REVIEW" | "APPROVED" | "REJECTED" | "PROCESSED";
export type Decision = "PENDING" | "APPROVED" | "REJECTED" | "MORE_INFO_REQUESTED";
export type SenderType = "CUSTOMER" | "AI_AGENT" | "SUPPORT_AGENT";

export interface User { id: number; name: string; email: string; role: Role; created_at: string }
export interface Order {
  id: number; customer_id: number; status: string; delivery_date: string | null; total_amount: number;
  item_name: string; category: string; item_price: number; details: string | null; created_at: string;
  return_window_days: number; return_window_ends: string | null; refundable: boolean;
  refund_status: RefundStatus | null; customer_name: string | null;
}
export interface Message { id: number; ticket_id: number; sender_type: SenderType; content: string; created_at: string }
export interface Ticket {
  id: number; customer_id: number; order_id: number | null; subject: string; description: string; category: string;
  status: TicketStatus; priority: Priority; created_at: string; updated_at: string;
  customer_name: string | null; customer_email: string | null;
}
export interface Refund {
  id: number; order_id: number; ticket_id: number | null; amount: number; reason: string; status: RefundStatus;
  requested_by: number; reviewed_by: number | null; transaction_ref: string | null; created_at: string;
  updated_at: string; item_name: string | null; customer_name: string | null;
}
export interface Escalation {
  id: number; ticket_id: number; refund_id: number | null; summary: string; reason: string; context: string;
  priority: Priority; assigned_to: number | null; decision: Decision; internal_note: string | null;
  created_at: string; updated_at: string; ticket_subject: string | null; customer_name: string | null;
  refund_amount: number | null;
}
export interface Note { id: number; ticket_id: number; author_id: number; author_name: string | null; content: string; created_at: string }
export interface TicketDetail extends Ticket {
  messages: Message[]; order: Order | null; refunds: Refund[]; escalated: boolean;
  customer: User | null; escalations: Escalation[]; internal_notes: Note[];
}
export interface Page<T> { items: T[]; total: number; page: number; page_size: number }
export interface ToolTrace { tool: string; ok: boolean; code: string | null; detail: string | null }
export interface ChatResult {
  customer_message: Message; ai_message: Message; actions: ToolTrace[]; ticket_status: TicketStatus;
  ai_mode: string; policy_excerpt: string | null;
}
export interface Dashboard {
  total_tickets: number; open_tickets: number; pending_tickets: number; escalated_tickets: number;
  resolved_tickets: number; refund_requests: number; approved_refunds: number; rejected_refunds: number;
  pending_refunds: number; recent_tickets: Ticket[];
}
export interface Customer extends User { order_count: number; ticket_count: number }
