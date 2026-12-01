import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ShieldAlert, ShieldCheck } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { adminApi, type AuditLogItem } from "./api";

export function AuditLogsPage() {
  const { user } = useAuth();
  const [actionFilter, setActionFilter] = useState("");
  const [entityFilter, setEntityFilter] = useState("");
  const [selected, setSelected] = useState<AuditLogItem | null>(null);
  const [chainResult, setChainResult] = useState<{
    valid: boolean;
    checked_count: number;
    broken_entry_id: number | null;
  } | null>(null);

  const logsQuery = useQuery({
    queryKey: ["audit-logs", { actionFilter, entityFilter }],
    queryFn: () =>
      adminApi.listAuditLogs({
        action: actionFilter || undefined,
        entity_type: entityFilter || undefined,
      }),
  });

  const handleVerifyChain = async () => {
    const res = await adminApi.verifyAuditChain();
    setChainResult(res);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Journal d&apos;audit</h1>
          <p className="text-xs text-slate-500">
            Table append-only immuable avec chaînage cryptographique SHA-256
          </p>
        </div>
        {user?.role.code === "ADMIN" && (
          <button
            type="button"
            onClick={handleVerifyChain}
            className="inline-flex items-center gap-2 rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white hover:bg-brand-800"
          >
            <ShieldCheck className="h-4 w-4" />
            <span>Vérifier l&apos;intégrité SHA-256</span>
          </button>
        )}
      </div>

      {chainResult && (
        <div
          className={`flex items-center gap-2 rounded-md border p-3 text-sm ${
            chainResult.valid
              ? "border-emerald-200 bg-emerald-50 text-emerald-900"
              : "border-red-200 bg-red-50 text-red-900"
          }`}
        >
          {chainResult.valid ? (
            <>
              <ShieldCheck className="h-4 w-4" />
              <span>
                Chaîne intègre : {chainResult.checked_count} événement(s) vérifié(s) sans rupture.
              </span>
            </>
          ) : (
            <>
              <ShieldAlert className="h-4 w-4" />
              <span>
                Alerte intégrité : rupture détectée à l&apos;entrée #{chainResult.broken_entry_id}.
              </span>
            </>
          )}
        </div>
      )}

      <div className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4 sm:flex-row">
        <input
          type="text"
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value)}
          placeholder="Filtrer par action (ex. ADMIN_REQUEST_OVERRIDE)..."
          className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          type="text"
          value={entityFilter}
          onChange={(e) => setEntityFilter(e.target.value)}
          placeholder="Entité (User, Request, Attachment...)"
          className="sm:w-64 rounded-md border border-slate-300 px-3 py-2 text-sm"
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-lg border border-slate-200 bg-white shadow-xs overflow-x-auto lg:col-span-2">
          {logsQuery.isLoading ? (
            <div className="p-6 text-sm text-slate-500">Chargement...</div>
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50 uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2.5">UTC</th>
                  <th className="px-3 py-2.5">Rôle</th>
                  <th className="px-3 py-2.5">Action</th>
                  <th className="px-3 py-2.5">Entité</th>
                  <th className="px-3 py-2.5">IP</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(logsQuery.data?.results ?? []).map((log) => (
                  <tr
                    key={log.event_uuid}
                    onClick={() => setSelected(log)}
                    className={`cursor-pointer hover:bg-slate-50 ${
                      selected?.event_uuid === log.event_uuid ? "bg-brand-50" : ""
                    }`}
                  >
                    <td className="px-3 py-2.5 font-mono text-slate-600">
                      {new Date(log.created_at).toISOString().replace("T", " ").slice(0, 19)}
                    </td>
                    <td className="px-3 py-2.5 text-slate-700">{log.actor_role || "SYSTEM"}</td>
                    <td className="px-3 py-2.5 font-mono font-medium text-slate-900">
                      {log.action}
                    </td>
                    <td className="px-3 py-2.5 text-slate-600">{log.entity_type}</td>
                    <td className="px-3 py-2.5 font-mono text-slate-500">
                      {log.ip_address ?? "-"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <aside className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs text-xs">
          <h2 className="text-sm font-semibold text-slate-900">Détail de l&apos;événement</h2>
          {!selected ? (
            <p className="mt-3 text-slate-500">Sélectionnez une ligne pour inspecter son hash et diff.</p>
          ) : (
            <div className="mt-3 space-y-3">
              <div>
                <p className="font-medium text-slate-500">Hash courant (SHA-256)</p>
                <p className="break-all font-mono text-[11px] text-slate-800">{selected.row_hash}</p>
              </div>
              <div>
                <p className="font-medium text-slate-500">Hash précédent</p>
                <p className="break-all font-mono text-[11px] text-slate-600">
                  {selected.previous_hash}
                </p>
              </div>
              <div>
                <p className="font-medium text-slate-500">Anciennes valeurs</p>
                <pre className="mt-1 overflow-x-auto rounded bg-slate-50 p-2 font-mono text-[11px]">
                  {JSON.stringify(selected.old_values, null, 2)}
                </pre>
              </div>
              <div>
                <p className="font-medium text-slate-500">Nouvelles valeurs</p>
                <pre className="mt-1 overflow-x-auto rounded bg-slate-50 p-2 font-mono text-[11px]">
                  {JSON.stringify(selected.new_values, null, 2)}
                </pre>
              </div>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
