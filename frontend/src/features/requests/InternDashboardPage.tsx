import { Link } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { FilePlus2, Clock, AlertCircle, CheckCircle2, FileText } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { requestsApi } from "./api";
import { StatCard } from "@/shared/ui/StatCard";
import { PriorityBadge, StatusBadge } from "@/shared/ui/StatusBadge";

export function InternDashboardPage() {
  const { user } = useAuth();
  const { data, isLoading, isError } = useQuery({
    queryKey: ["reporting", "intern-dashboard"],
    queryFn: requestsApi.getInternDashboard,
  });

  if (isLoading) {
    return <div className="text-sm text-slate-600">Chargement de votre tableau de bord...</div>;
  }

  if (isError || !data) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-800">
        Impossible de charger les indicateurs de votre espace.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">
            Bonjour {user?.first_name}
          </h1>
          {data.profile && (
            <p className="mt-1 text-sm text-slate-600">
              Département : {data.profile.department} • Du {data.profile.start_date} au{" "}
              {data.profile.planned_end_date}
            </p>
          )}
        </div>
        {!user?.is_read_only && (
          <Link
            to="/requests/new"
            className="inline-flex items-center gap-2 rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white hover:bg-brand-800"
          >
            <FilePlus2 className="h-4 w-4" />
            <span>Nouvelle demande</span>
          </Link>
        )}
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Brouillons" value={data.counts.drafts} icon={<FileText className="h-4 w-4" />} />
        <StatCard title="En cours" value={data.counts.in_progress} icon={<Clock className="h-4 w-4" />} />
        <StatCard
          title="Infos attendues"
          value={data.counts.info_requested}
          tone={data.counts.info_requested > 0 ? "warning" : "default"}
          icon={<AlertCircle className="h-4 w-4" />}
        />
        <StatCard
          title="Incidents à confirmer"
          value={data.counts.incidents_to_confirm}
          tone={data.counts.incidents_to_confirm > 0 ? "success" : "default"}
          icon={<CheckCircle2 className="h-4 w-4" />}
        />
      </div>

      {data.action_required.length > 0 && (
        <section className="rounded-lg border border-amber-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">Actions requises de votre part</h2>
          <ul className="mt-3 divide-y divide-slate-100">
            {data.action_required.map((item) => (
              <li key={item.id} className="flex items-center justify-between gap-4 py-3">
                <div>
                  <span className="font-mono text-xs text-slate-500">{item.reference_number}</span>
                  <p className="text-sm font-medium text-slate-900">{item.title}</p>
                </div>
                <div className="flex items-center gap-3">
                  <StatusBadge status={item.status} />
                  <Link
                    to={`/requests/${item.id}`}
                    className="rounded-md border border-slate-300 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Ouvrir
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-slate-900">Mes demandes récentes</h2>
          <Link to="/requests/mine" className="text-sm font-medium text-brand-600 hover:underline">
            Tout voir
          </Link>
        </div>
        {data.recent_requests.length === 0 ? (
          <p className="mt-4 text-sm text-slate-500">Aucune demande créée pour le moment.</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-4">Référence</th>
                  <th className="py-2 pr-4">Titre</th>
                  <th className="py-2 pr-4">Type</th>
                  <th className="py-2 pr-4">Priorité</th>
                  <th className="py-2">Statut</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.recent_requests.map((req) => (
                  <tr key={req.id} className="hover:bg-slate-50">
                    <td className="py-2.5 pr-4 font-mono text-xs">
                      <Link to={`/requests/${req.id}`} className="text-brand-600 hover:underline">
                        {req.reference_number}
                      </Link>
                    </td>
                    <td className="py-2.5 pr-4 font-medium text-slate-900">{req.title}</td>
                    <td className="py-2.5 pr-4 text-slate-600">{req.request_type__name}</td>
                    <td className="py-2.5 pr-4">
                      <PriorityBadge priority={req.priority} />
                    </td>
                    <td className="py-2.5">
                      <StatusBadge status={req.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
