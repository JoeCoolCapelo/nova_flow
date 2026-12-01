import { useState } from "react";
import { Link } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { FilePlus2, Search } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { requestsApi } from "./api";
import { PriorityBadge, StatusBadge } from "@/shared/ui/StatusBadge";

export function MyRequestsPage() {
  const { user } = useAuth();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: ["requests", "mine", { search, status, page }],
    queryFn: () =>
      requestsApi.listRequests({
        scope: "mine",
        search,
        status,
        page,
      }),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">Mes demandes</h1>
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

      <div className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Rechercher par référence ou titre..."
            className="w-full rounded-md border border-slate-300 pl-9 pr-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
          />
        </div>
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
          className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">Tous les statuts</option>
          <option value="DRAFT">Brouillon</option>
          <option value="SUBMITTED">Soumise</option>
          <option value="IN_PROGRESS">En cours de traitement</option>
          <option value="INFO_REQUESTED">Information demandée</option>
          <option value="TRANSMITTED">Transmise</option>
          <option value="RESOLVED">Résolue</option>
          <option value="APPROVED">Approuvée</option>
          <option value="REJECTED">Rejetée</option>
          <option value="CLOSED">Clôturée</option>
          <option value="CANCELLED">Annulée</option>
        </select>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white shadow-xs">
        {isLoading ? (
          <div className="p-6 text-sm text-slate-500">Chargement...</div>
        ) : !data || data.results.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            Aucune demande ne correspond à vos critères.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Référence</th>
                  <th className="px-4 py-3">Titre</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Priorité</th>
                  <th className="px-4 py-3">Statut</th>
                  <th className="px-4 py-3">Créée le</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.results.map((req) => (
                  <tr key={req.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs">
                      <Link to={`/requests/${req.id}`} className="text-brand-600 hover:underline">
                        {req.reference_number}
                      </Link>
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-900">
                      <Link to={`/requests/${req.id}`} className="hover:underline">
                        {req.title}
                      </Link>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{req.request_type_name}</td>
                    <td className="px-4 py-3">
                      <PriorityBadge priority={req.priority} />
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={req.status} />
                    </td>
                    <td className="px-4 py-3 text-slate-500">
                      {new Date(req.created_at).toLocaleDateString("fr-FR")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {data && data.count > 20 && (
          <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs text-slate-600">
            <span>Total : {data.count} demandes</span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={!data.previous}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="rounded border border-slate-300 px-2.5 py-1 disabled:opacity-40"
              >
                Précédent
              </button>
              <button
                type="button"
                disabled={!data.next}
                onClick={() => setPage((p) => p + 1)}
                className="rounded border border-slate-300 px-2.5 py-1 disabled:opacity-40"
              >
                Suivant
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
