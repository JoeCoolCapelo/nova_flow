import { Suspense, lazy } from "react";
import { Navigate, Route, Routes } from "react-router";
import { AuthProvider, getHomePathForRole, useAuth } from "@/features/auth/AuthContext";
import { LoginPage } from "@/features/auth/LoginPage";
import { PasswordResetPage } from "@/features/auth/PasswordResetPage";
import { InternDashboardPage } from "@/features/requests/InternDashboardPage";
import { MyRequestsPage } from "@/features/requests/MyRequestsPage";
import { NewRequestPage } from "@/features/requests/NewRequestPage";
import { RequestDetailPage } from "@/features/requests/RequestDetailPage";
import { RequestQueuePage } from "@/features/requests/RequestQueuePage";
import { RequestReviewPage } from "@/features/requests/RequestReviewPage";
import { InternDetailPage } from "@/features/interns/InternDetailPage";
import { InternsListPage } from "@/features/interns/InternsListPage";
import { MyProfilePage } from "@/features/interns/MyProfilePage";
import { OmDashboardPage } from "@/features/interns/OmDashboardPage";
import { ProtectedRoute } from "@/app/ProtectedRoute";

const TasksPage = lazy(() =>
  import("@/features/tasks/TasksPage").then((m) => ({ default: m.TasksPage })),
);
const ReportsPage = lazy(() =>
  import("@/features/reporting/ReportsPage").then((m) => ({ default: m.ReportsPage })),
);
const NotificationsPage = lazy(() =>
  import("@/features/notifications/NotificationsPage").then((m) => ({
    default: m.NotificationsPage,
  })),
);
const AdminUsersPage = lazy(() =>
  import("@/features/admin/AdminUsersPage").then((m) => ({ default: m.AdminUsersPage })),
);
const AdminCatalogPage = lazy(() =>
  import("@/features/admin/AdminCatalogPage").then((m) => ({ default: m.AdminCatalogPage })),
);
const AdminSettingsPage = lazy(() =>
  import("@/features/admin/AdminSettingsPage").then((m) => ({ default: m.AdminSettingsPage })),
);
const AuditLogsPage = lazy(() =>
  import("@/features/admin/AuditLogsPage").then((m) => ({ default: m.AuditLogsPage })),
);

function RoleLandingRedirect() {
  const { user, isLoading } = useAuth();
  if (isLoading) return null;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={getHomePathForRole(user.role.code)} replace />;
}

export function App() {
  return (
    <AuthProvider>
      <Suspense
        fallback={
          <div className="flex min-h-screen items-center justify-center text-sm text-slate-500">
            Chargement...
          </div>
        }
      >
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/reset-password" element={<PasswordResetPage mode="reset" />} />
          <Route path="/accept-invitation" element={<PasswordResetPage mode="invite" />} />
          <Route path="/" element={<RoleLandingRedirect />} />

          <Route element={<ProtectedRoute allowedRoles={["INTERN"]} />}>
            <Route path="/intern/dashboard" element={<InternDashboardPage />} />
            <Route path="/intern/profile" element={<MyProfilePage />} />
          </Route>

          <Route element={<ProtectedRoute allowedRoles={["INTERN", "OFFICE_MANAGER"]} />}>
            <Route path="/requests/mine" element={<MyRequestsPage />} />
            <Route path="/requests/new" element={<NewRequestPage />} />
            <Route path="/requests/:id" element={<RequestDetailPage />} />
          </Route>

          <Route element={<ProtectedRoute allowedRoles={["OFFICE_MANAGER", "ADMIN"]} />}>
            <Route path="/om/dashboard" element={<OmDashboardPage />} />
            <Route path="/om/interns" element={<InternsListPage />} />
            <Route path="/om/interns/:id" element={<InternDetailPage />} />
            <Route path="/om/requests" element={<RequestQueuePage />} />
            <Route path="/om/requests/:id" element={<RequestReviewPage />} />
            <Route path="/om/tasks" element={<TasksPage />} />
            <Route path="/om/reports" element={<ReportsPage />} />
            <Route path="/admin/audit" element={<AuditLogsPage />} />
          </Route>

          <Route element={<ProtectedRoute allowedRoles={["ADMIN"]} />}>
            <Route path="/admin/users" element={<AdminUsersPage />} />
            <Route path="/admin/catalog" element={<AdminCatalogPage />} />
            <Route path="/admin/settings" element={<AdminSettingsPage />} />
          </Route>

          <Route element={<ProtectedRoute />}>
            <Route path="/notifications" element={<NotificationsPage />} />
          </Route>

          <Route path="*" element={<RoleLandingRedirect />} />
        </Routes>
      </Suspense>
    </AuthProvider>
  );
}
