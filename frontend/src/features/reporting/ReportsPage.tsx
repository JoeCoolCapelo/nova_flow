import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { apiRequest } from "@/shared/api/client";
import { StatCard } from "@/shared/ui/StatCard";

interface KpiResponse {
  total_requests: number;
  avg_decision_hours: number;
  avg_incident_resolution_hours: number;
  by_status: Array<{ status: string; total: number }>;
  by_type: Array<{ request_type__name: string; total: number }>;
  recurring_incidents: Array<{ location: string; category: string; count: number }>;
  unpaid_approved_requests: Array<{
    id: string;
    reference_number: string;
    title: string;
    requester__first_name: string;
    requester__last_name: string;
  }>;
}

export function ReportsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["reporting", "kpi"],
    queryFn: () => apiRequest<KpiResponse>("/reporting/kpi/"),
  });

  if (isLoading) return <div className="text-sm text-slate-600">Chargement des rapports...</div>;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">Rapports & Exports</h1>
        <div className="flex gap-2">
          <a
            href="/api/v1/reporting/exports/excel/"
            className="inline-flex items-center gap-2 rounded-md border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-4 w-4" />
            <span>Export Excel</span>
          </a>
          <a
            href="/api/v1/reporting/exports/pdf/"
            className="inline-flex items-center gap-2 rounded-md bg-brand-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-brand-800"
          >
            <Download className="h-4 w-4" />
            <span>Export PDF</span>
          </a>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <StatCard title="Total demandes (hors brouillons)" value={data.total_requests} />
        <StatCard title="Délai moyen de décision" value={`${data.avg_decision_hours} h`} />
        <StatCard
          title="Résolution moyenne incidents"
          value={`${data.avg_incident_resolution_hours} h`}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">Pannes récurrentes par lieu</h2>
          {data.recurring_incidents.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">Aucune récurrence détectée.</p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100 text-sm">
              {data.recurring_incidents.map((inc, idx) => (
                <li key={idx} className="flex justify-between py-2">
                  <span>
                    {inc.location} ({inc.category})
                  </span>
                  <span className="font-semibold text-red-700">{inc.count} incidents</span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">
            Remboursements approuvés à payer (RG-32)
          </h2>
          {data.unpaid_approved_requests.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">Aucun paiement en attente.</p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100 text-sm">
              {data.unpaid_approved_requests.map((r) => (
                <li key={r.id} className="flex justify-between py-2">
                  <span>
                    <span className="font-mono text-xs text-slate-500">{r.reference_number}</span>{" "}
                    {r.title}
                  </span>
                  <span className="text-slate-600">
                    {r.requester__first_name} {r.requester__last_name}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
