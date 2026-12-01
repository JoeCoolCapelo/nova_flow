import { useState } from "react";
import { Link } from "react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { requestsApi } from "./api";
import { PriorityBadge, StatusBadge } from "@/shared/ui/StatusBadge";

export function RequestQueuePage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [scope, setScope] = useState<"queue" | "default">("queue");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);

  const { data, isLoading } = useQuery({
    queryKey: ["requests", "om-queue", { scope, search, status, page }],
    queryFn: () =>
      requestsApi.listRequests({
        scope,
        search,
        status,
        page,
      }),
  });

  const handleTakeCharge = async (reqId: string) => {
    await requestsApi.takeCharge(reqId);
    await queryClient.invalidateQueries({ queryKey: ["requests"] });
    await queryClient.invalidateQueries({ queryKey: ["reporting"] });
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">File de traitement</h1>
        <div className="inline-flex rounded-md border border-slate-200 bg-white p-1">
          <button
            type="button"
            onClick={() => {
              setScope("queue");
              setPage(1);
            }}
            className={`rounded px-3 py-1.5 text-xs font-medium ${
              scope === "queue" ? "bg-brand-900 text-white" : "text-slate-600"
            }`}
          >
            À traiter
          </button>
          <button
            type="button"
            onClick={() => {
              setScope("default");
              setPage(1);
            }}
            className={`rounded px-3 py-1.5 text-xs font-medium ${
              scope === "default" ? "bg-brand-900 text-white" : "text-slate-600"
            }`}
          >
            Historique complet
          </button>
        </div>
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
            placeholder="Rechercher référence, titre, lieu..."
            className="w-full rounded-md border border-slate-300 pl-9 pr-3 py-2 text-sm"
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
          <option value="SUBMITTED">Soumise</option>
          <option value="IN_PROGRESS">En cours</option>
          <option value="INFO_REQUESTED">Info demandée</option>
          <option value="TRANSMITTED">Transmise</option>
          <option value="RESOLVED">Résolue</option>
          <option value="APPROVED">Approuvée</option>
          <option value="REJECTED">Rejetée</option>
          <option value="CLOSED">Clôturée</option>
        </select>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white shadow-xs">
        {isLoading ? (
          <div className="p-6 text-sm text-slate-500">Chargement...</div>
        ) : !data || data.results.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">Aucune demande trouvée.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Réf.</th>
                  <th className="px-4 py-3">Demandeur</th>
                  <th className="px-4 py-3">Objet</th>
                  <th className="px-4 py-3">Priorité</th>
                  <th className="px-4 py-3">Statut</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.results.map((req) => {
                  const canTake =
                    req.status === "SUBMITTED" &&
                    req.requester_id !== user?.id &&
                    ((user?.role.code === "OFFICE_MANAGER" && req.requester_role === "INTERN") ||
                      (user?.role.code === "ADMIN" && req.requester_role !== "INTERN"));
                  return (
                    <tr key={req.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-mono text-xs">
                        <Link to={`/om/requests/${req.id}`} className="text-brand-600 hover:underline">
                          {req.reference_number}
                        </Link>
                      </td>
                      <td className="px-4 py-3 text-slate-700">{req.requester_name}</td>
                      <td className="px-4 py-3 font-medium text-slate-900">{req.title}</td>
                      <td className="px-4 py-3">
                        <PriorityBadge priority={req.priority} />
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge status={req.status} />
                      </td>
                      <td className="px-4 py-3 text-right">
                        {canTake ? (
                          <button
                            type="button"
                            onClick={() => handleTakeCharge(req.id)}
                            className="rounded-md bg-brand-900 px-3 py-1 text-xs font-medium text-white hover:bg-brand-800"
                          >
                            Prendre en charge
                          </button>
                        ) : (
                          <Link
                            to={`/om/requests/${req.id}`}
                            className="rounded-md border border-slate-300 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                          >
                            Ouvrir
                          </Link>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
