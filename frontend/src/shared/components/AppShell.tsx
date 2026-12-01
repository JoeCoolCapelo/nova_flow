import { useState, type ReactNode } from "react";
import { NavLink, useNavigate } from "react-router";
import { useQuery } from "@tanstack/react-query";
import {
  Bell,
  CheckSquare,
  ClipboardList,
  FilePlus2,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  ScrollText,
  Settings,
  ShieldAlert,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import type { RoleCode } from "@/features/auth/types";
import type { PaginatedResponse } from "@/features/requests/types";
import { apiRequest } from "@/shared/api/client";

interface NavItem {
  label: string;
  to: string;
  icon: ReactNode;
}

const NAV_BY_ROLE: Record<RoleCode, NavItem[]> = {
  INTERN: [
    { label: "Tableau de bord", to: "/intern/dashboard", icon: <LayoutDashboard className="h-4 w-4" /> },
    { label: "Mes demandes", to: "/requests/mine", icon: <FileText className="h-4 w-4" /> },
    { label: "Nouvelle demande", to: "/requests/new", icon: <FilePlus2 className="h-4 w-4" /> },
    { label: "Ma fiche", to: "/intern/profile", icon: <Users className="h-4 w-4" /> },
  ],
  OFFICE_MANAGER: [
    { label: "Tableau de bord", to: "/om/dashboard", icon: <LayoutDashboard className="h-4 w-4" /> },
    { label: "Stagiaires", to: "/om/interns", icon: <Users className="h-4 w-4" /> },
    { label: "File de traitement", to: "/om/requests", icon: <ClipboardList className="h-4 w-4" /> },
    { label: "Tâches", to: "/om/tasks", icon: <CheckSquare className="h-4 w-4" /> },
    { label: "Rapports", to: "/om/reports", icon: <ScrollText className="h-4 w-4" /> },
    { label: "Mes demandes", to: "/requests/mine", icon: <FileText className="h-4 w-4" /> },
    { label: "Mes traces d'audit", to: "/admin/audit", icon: <ShieldAlert className="h-4 w-4" /> },
  ],
  ADMIN: [
    { label: "Utilisateurs", to: "/admin/users", icon: <Users className="h-4 w-4" /> },
    { label: "Types & Services", to: "/admin/catalog", icon: <Settings className="h-4 w-4" /> },
    { label: "Paramètres", to: "/admin/settings", icon: <Settings className="h-4 w-4" /> },
    { label: "Journal d'audit", to: "/admin/audit", icon: <ShieldAlert className="h-4 w-4" /> },
    { label: "Stagiaires", to: "/om/interns", icon: <Users className="h-4 w-4" /> },
    { label: "Demandes", to: "/om/requests", icon: <ClipboardList className="h-4 w-4" /> },
  ],
};

export function AppShell({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const unreadQuery = useQuery({
    queryKey: ["notifications", "unread-count"],
    queryFn: () =>
      apiRequest<PaginatedResponse<{ id: string }>>("/notifications/?unread=true&page_size=1"),
    enabled: Boolean(user),
    refetchInterval: 60_000,
  });

  if (!user) return null;

  const unreadCount = unreadQuery.data?.count ?? 0;
  const navItems = NAV_BY_ROLE[user.role.code];

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const sidebarContent = (
    <div className="flex h-full flex-col bg-brand-950 text-slate-100">
      <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
        <span className="text-sm font-semibold tracking-wide text-white">NOVATEC FLOW</span>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="rounded p-1 text-slate-300 hover:bg-white/10 lg:hidden"
          aria-label="Fermer le menu"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-4" aria-label="Navigation principale">
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition ${
                isActive
                  ? "bg-brand-800 text-white"
                  : "text-slate-300 hover:bg-white/5 hover:text-white"
              }`
            }
          >
            {item.icon}
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-white/10 p-4">
        <p className="truncate text-xs font-medium text-white">
          {user.first_name} {user.last_name}
        </p>
        <p className="truncate text-xs text-slate-400">{user.role.name}</p>
        <button
          type="button"
          onClick={handleLogout}
          className="mt-3 flex w-full items-center gap-2 rounded-md border border-white/15 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/10"
        >
          <LogOut className="h-3.5 w-3.5" />
          <span>Déconnexion</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      <aside className="hidden w-60 shrink-0 lg:block">{sidebarContent}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div className="w-64">{sidebarContent}</div>
          <div
            className="flex-1 bg-slate-900/50"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-4 lg:px-8">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="rounded-md p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            aria-label="Ouvrir le menu"
          >
            <Menu className="h-5 w-5" />
          </button>

          <div className="ml-auto flex items-center gap-4">
            <NavLink
              to="/notifications"
              className="relative rounded-md p-2 text-slate-600 hover:bg-slate-100"
              aria-label="Notifications"
            >
              <Bell className="h-5 w-5" />
              {unreadCount > 0 && (
                <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-semibold text-white">
                  {unreadCount > 99 ? "99+" : unreadCount}
                </span>
              )}
            </NavLink>
            <span className="hidden text-sm font-medium text-slate-700 sm:inline">
              {user.email}
            </span>
          </div>
        </header>

        {user.is_read_only && (
          <div className="border-b border-amber-200 bg-amber-50 px-4 py-2.5 text-sm text-amber-900 lg:px-8">
            Votre stage est arrivé à échéance : votre compte est actuellement en{" "}
            <strong>lecture seule</strong>.
          </div>
        )}

        <main className="flex-1 p-4 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
