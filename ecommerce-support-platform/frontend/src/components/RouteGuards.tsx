import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { Spinner } from "./ui";

/** UX only. The backend enforces authorization on every request regardless of what this renders. */
export function RequireRole({ staff }: { staff: boolean }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="flex h-full items-center justify-center"><Spinner className="h-8 w-8" /></div>;
  if (!user) return <Navigate to={staff ? "/admin/login" : "/login"} replace />;
  if (staff && user.role === "CUSTOMER") return <Navigate to="/" replace />;
  if (!staff && user.role !== "CUSTOMER") return <Navigate to="/admin" replace />;
  return <Outlet />;
}
