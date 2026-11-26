import { useEffect, type ReactNode } from "react";
import { label } from "../utils/format";

const badgeColors: Record<string, string> = {
  OPEN: "bg-sky-50 text-sky-800 ring-sky-200",
  PENDING: "bg-amber-50 text-amber-800 ring-amber-200",
  ESCALATED: "bg-saffron-50 text-saffron-700 ring-orange-300",
  RESOLVED: "bg-brand-50 text-brand-700 ring-brand-100",
  CLOSED: "bg-slate-100 text-slate-700 ring-slate-300",
  LOW: "bg-slate-100 text-slate-700 ring-slate-300",
  MEDIUM: "bg-sky-50 text-sky-800 ring-sky-200",
  HIGH: "bg-orange-50 text-orange-800 ring-orange-300",
  URGENT: "bg-rose-50 text-rose-800 ring-rose-300",
  PENDING_REVIEW: "bg-saffron-50 text-saffron-700 ring-orange-300",
  APPROVED: "bg-brand-50 text-brand-700 ring-brand-100",
  PROCESSED: "bg-brand-50 text-brand-700 ring-brand-100",
  REJECTED: "bg-rose-50 text-rose-800 ring-rose-300",
  MORE_INFO_REQUESTED: "bg-amber-50 text-amber-800 ring-amber-200",
  DELIVERED: "bg-brand-50 text-brand-700 ring-brand-100",
  SHIPPED: "bg-sky-50 text-sky-800 ring-sky-200",
  PROCESSING: "bg-amber-50 text-amber-800 ring-amber-200",
  CANCELLED: "bg-slate-100 text-slate-700 ring-slate-300",
};

export function Badge({ value }: { value: string }) {
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${badgeColors[value] ?? "bg-slate-100 text-slate-700 ring-slate-300"}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden />
      {label(value)}
    </span>
  );
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
        {subtitle && <p className="mt-1 max-w-prose text-sm text-ink-500">{subtitle}</p>}
      </div>
      {actions}
    </div>
  );
}

export function Spinner({ className = "h-5 w-5" }: { className?: string }) {
  return <span className={`inline-block animate-spin rounded-full border-2 border-brand-600 border-t-transparent ${className}`} role="status" aria-label="Loading" />;
}

export function Skeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-3" aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-14 animate-pulse rounded-md bg-paper-line/70" />
      ))}
    </div>
  );
}

export function EmptyState({ title, text, action }: { title: string; text?: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center rounded-lg border border-dashed border-paper-line bg-white px-6 py-12 text-center">
      <p className="font-semibold">{title}</p>
      {text && <p className="mt-1 max-w-sm text-sm text-ink-500">{text}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-rose-300 bg-rose-50 px-4 py-3 text-sm text-rose-900">
      <span>{message}</span>
      {onRetry && <button className="btn-secondary" onClick={onRetry}>Try again</button>}
    </div>
  );
}

export function Stat({ title, value, tone = "default" }: { title: string; value: number | string; tone?: "default" | "warn" }) {
  return (
    <div className={`card p-4 ${tone === "warn" ? "border-orange-300 bg-saffron-50" : ""}`}>
      <p className="text-sm text-ink-500">{title}</p>
      <p className="mt-1 text-3xl font-bold tabular-nums">{value}</p>
    </div>
  );
}

export function Field({ id, label: text, error, children }: { id: string; label: string; error?: string; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={id} className="label">{text}</label>
      {children}
      {error && <p className="mt-1 text-sm text-rose-700" role="alert">{error}</p>}
    </div>
  );
}

export function Modal({ open, title, onClose, children }: { open: boolean; title: string; onClose: () => void; children: ReactNode }) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-40 flex items-end justify-center bg-ink-950/50 p-0 sm:items-center sm:p-4" onMouseDown={onClose}>
      <div role="dialog" aria-modal="true" aria-label={title} onMouseDown={(e) => e.stopPropagation()}
        className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-t-xl bg-white p-6 shadow-xl sm:rounded-xl">
        <h2 className="mb-4 text-lg font-bold">{title}</h2>
        {children}
      </div>
    </div>
  );
}

export function Pagination({ page, pageSize, total, onChange }: { page: number; pageSize: number; total: number; onChange: (p: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  return (
    <div className="mt-4 flex items-center justify-between text-sm text-ink-500">
      <span>{total} result{total === 1 ? "" : "s"} - page {page} of {pages}</span>
      <div className="flex gap-2">
        <button className="btn-secondary" disabled={page <= 1} onClick={() => onChange(page - 1)}>Previous</button>
        <button className="btn-secondary" disabled={page >= pages} onClick={() => onChange(page + 1)}>Next</button>
      </div>
    </div>
  );
}

export function KeyValue({ items }: { items: [string, ReactNode][] }) {
  return (
    <dl className="grid grid-cols-1 gap-x-6 gap-y-3 sm:grid-cols-2">
      {items.map(([k, v]) => (
        <div key={k}>
          <dt className="text-xs font-semibold text-ink-500">{k}</dt>
          <dd className="mt-0.5 text-sm">{v}</dd>
        </div>
      ))}
    </dl>
  );
}
