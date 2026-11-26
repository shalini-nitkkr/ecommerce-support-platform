import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

interface Props { area: "customer" | "admin" }

const customerNav = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/orders", label: "My orders" },
  { to: "/tickets", label: "Tickets" },
  { to: "/chat", label: "AI chat" },
  { to: "/profile", label: "Profile" },
];
const adminNav = [
  { to: "/admin", label: "Dashboard", end: true },
  { to: "/admin/tickets", label: "Tickets" },
  { to: "/admin/escalations", label: "Escalations" },
  { to: "/admin/refunds", label: "Refund requests" },
  { to: "/admin/customers", label: "Customers" },
  { to: "/admin/orders", label: "Orders" },
];

export default function AppLayout({ area }: Props) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const nav = area === "admin" ? adminNav : customerNav;

  const signOut = async () => {
    await logout();
    navigate(area === "admin" ? "/admin/login" : "/login");
  };

  const sidebar = (
    <div className="flex h-full flex-col bg-ink-900 text-white">
      <div className="px-5 py-5">
        <p className="text-lg font-bold tracking-tight">ShopSphere</p>
        <p className="text-xs text-ink-300">{area === "admin" ? "Support console" : "Help centre"}</p>
      </div>
      <nav className="flex-1 space-y-1 px-3" aria-label="Main">
        {nav.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.end} onClick={() => setOpen(false)}
            className={({ isActive }) => `block rounded-md px-3 py-2 text-sm font-semibold ${isActive ? "bg-brand-600 text-white" : "text-ink-300 hover:bg-ink-800 hover:text-white"}`}>
            {n.label}
          </NavLink>
        ))}
      </nav>
      <div className="border-t border-ink-700 p-4">
        <p className="truncate text-sm font-semibold">{user?.name}</p>
        <p className="truncate text-xs text-ink-300">{user?.email}</p>
        <button onClick={signOut} className="mt-3 w-full rounded-md border border-ink-700 px-3 py-1.5 text-sm font-semibold hover:bg-ink-800">Sign out</button>
      </div>
    </div>
  );

  return (
    <div className="flex h-full">
      <aside className="hidden w-60 shrink-0 md:block">{sidebar}</aside>
      {open && (
        <div className="fixed inset-0 z-30 md:hidden" onClick={() => setOpen(false)}>
          <div className="absolute inset-0 bg-ink-950/50" />
          <aside className="absolute inset-y-0 left-0 w-64" onClick={(e) => e.stopPropagation()}>{sidebar}</aside>
        </div>
      )}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 border-b border-paper-line bg-white px-4 py-3 md:hidden">
          <button className="btn-secondary px-3" onClick={() => setOpen(true)} aria-label="Open menu">Menu</button>
          <span className="font-bold">ShopSphere</span>
        </header>
        <main className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8">
          <div className="mx-auto max-w-6xl"><Outlet /></div>
        </main>
      </div>
    </div>
  );
}
