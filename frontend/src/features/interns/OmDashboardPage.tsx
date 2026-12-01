import { Link } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, CheckSquare, Clock, Users } from "lucide-react";
import { internsApi } from "./api";
import { StatCard } from "@/shared/ui/StatCard";
import { PriorityBadge, StatusBadge } from "@/shared/ui/StatusBadge";

export function OmDashboardPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["reporting", "om-dashboard"],
    queryFn: internsApi.getManagementDashboard,
  });

  if (isLoading) return <div className="text-sm text-slate-600">Chargement du pilotage...</div>;
  if (isError || !data) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-800">
        Impossible de charger le tableau de bord Office Manager.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">Pilotage Office Manager</h1>
        <Link
          to="/om/interns"
          className="inline-flex items-center gap-2 rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white hover:bg-brand-800"
        >
          <Users className="h-4 w-4" />
          <span>Gérer les stagiaires</span>
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Stagiaires actifs"
          value={data.intern_counts.active}
          subtitle={`${data.intern_counts.ending_soon} fin(s) sous 30 jours`}
          icon={<Users className="h-4 w-4" />}
        />
        <StatCard
          title="À prendre en charge"
          value={data.request_counts.submitted}
          subtitle={`${data.request_counts.in_progress} en traitement`}
          tone={data.request_counts.submitted > 0 ? "warning" : "default"}
          icon={<Clock className="h-4 w-4" />}
        />
        <StatCard
          title="Incidents bloquants"
          value={data.request_counts.blocking_incidents}
          tone={data.request_counts.blocking_incidents > 0 ? "danger" : "default"}
          icon={<AlertTriangle className="h-4 w-4" />}
        />
        <StatCard
          title="Tâches ouvertes"
          value={data.open_tasks_count}
          subtitle={`${data.request_counts.unpaid_approved} remboursement(s) à payer`}
          icon={<CheckSquare className="h-4 w-4" />}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs lg:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">File prioritaire</h2>
            <Link to="/om/requests" className="text-sm font-medium text-brand-600 hover:underline">
              File complète
            </Link>
          </div>

          {data.urgent_queue.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">Aucune demande en attente.</p>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="py-2 pr-4">Réf.</th>
                    <th className="py-2 pr-4">Demandeur</th>
                    <th className="py-2 pr-4">Objet</th>
                    <th className="py-2 pr-4">Priorité</th>
                    <th className="py-2">Statut</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.urgent_queue.map((item) => (
                    <tr key={item.id} className="hover:bg-slate-50">
                      <td className="py-2.5 pr-4 font-mono text-xs">
                        <Link to={`/om/requests/${item.id}`} className="text-brand-600 hover:underline">
                          {item.reference_number}
                        </Link>
                      </td>
                      <td className="py-2.5 pr-4 text-slate-700">
                        {item.requester__first_name} {item.requester__last_name}
                      </td>
                      <td className="py-2.5 pr-4 font-medium text-slate-900">{item.title}</td>
                      <td className="py-2.5 pr-4">
                        <PriorityBadge priority={item.priority} />
                      </td>
                      <td className="py-2.5">
                        <StatusBadge status={item.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">Fins de stage proches (30j)</h2>
          {data.ending_interns.length === 0 ? (
            <p className="mt-4 text-sm text-slate-500">Aucune sortie prévue dans les 30 jours.</p>
          ) : (
            <ul className="mt-4 divide-y divide-slate-100">
              {data.ending_interns.map((intern) => (
                <li key={intern.id} className="flex items-center justify-between py-2.5 text-sm">
                  <div>
                    <Link
                      to={`/om/interns/${intern.id}`}
                      className="font-medium text-slate-900 hover:underline"
                    >
                      {intern.user__first_name} {intern.user__last_name}
                    </Link>
                    <p className="text-xs text-slate-500">{intern.department__name}</p>
                  </div>
                  <span className="font-mono text-xs text-amber-800">{intern.planned_end_date}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
