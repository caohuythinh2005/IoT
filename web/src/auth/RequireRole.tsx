import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "./AuthContext";
import type { Role } from "../api/types";
import { useT } from "../i18n";

/** Route guard. No roles = any signed-in user. A wrong role is redirected home;
 *  the backend still enforces permissions (403) — this only hides dead ends. */
export function RequireRole({ roles }: { roles?: Role[] }) {
  const { user, loading } = useAuth();
  const t = useT();
  const location = useLocation();

  if (loading) return <p className="empty">{t("common.loading")}</p>;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />;
  return <Outlet />;
}
