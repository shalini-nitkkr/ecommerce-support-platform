import type { ReactNode } from "react";

export default function AuthShell({ title, subtitle, children, footer }: { title: string; subtitle: string; children: ReactNode; footer: ReactNode }) {
  return (
    <div className="grid min-h-full md:grid-cols-2">
      <div className="hidden flex-col justify-between bg-ink-900 p-10 text-white md:flex">
        <p className="text-xl font-bold tracking-tight">ShopSphere</p>
        <div>
          <p className="max-w-sm text-3xl font-bold leading-tight">Track your order. Get a refund decision without the wait.</p>
          <p className="mt-3 max-w-sm text-ink-300">Our assistant checks your order and our return policy, and a support specialist reviews anything above ₹5,000.</p>
        </div>
        <p className="text-xs text-ink-300">Demo environment - no real payments are made.</p>
      </div>
      <div className="flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <h1 className="text-2xl font-bold">{title}</h1>
          <p className="mb-6 mt-1 text-sm text-ink-500">{subtitle}</p>
          {children}
          <div className="mt-6 text-sm text-ink-500">{footer}</div>
        </div>
      </div>
    </div>
  );
}
