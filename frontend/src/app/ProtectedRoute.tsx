import { Navigate, Outlet } from "react-router";z
import { getHomePathForRole, useAuth } from "@/features/auth/AuthContext";
import type { RoleCode } from "@/features/auth/types";
import { AppShell } from "@/shared/components/AppShell";

export function ProtectedRoute({ allowedRoles }: { allowedRoles?: RoleCode[] }) {
  const { user, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Chargement de la session...
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role.code)) {
    return <Navigate to={getHomePathForRole(user.role.code)} replace />;
  }

  return (
    <AppShell>
      <Outlet />
    </AppShell>
  );
}
