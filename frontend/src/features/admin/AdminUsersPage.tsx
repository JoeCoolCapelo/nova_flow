import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, ShieldCheck, UserX, X } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import type { RoleCode } from "@/features/auth/types";
import { ApiError } from "@/shared/api/client";
import { ConfirmModal } from "@/shared/ui/ConfirmModal";
import { adminApi, type ManagedUserItem } from "./api";

export function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const queryClient = useQueryClient();

  const [roleFilter, setRoleFilter] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [deactivateTarget, setDeactivateTarget] = useState<ManagedUserItem | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [formState, setFormState] = useState<{
    email: string;
    first_name: string;
    last_name: string;
    phone: string;
    role_code: RoleCode;
  }>({
    email: "",
    first_name: "",
    last_name: "",
    phone: "",
    role_code: "OFFICE_MANAGER",
  });

  const usersQuery = useQuery({
    queryKey: ["admin", "users", { roleFilter }],
    queryFn: () => adminApi.listUsers({ role_code: roleFilter }),
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: ["admin", "users"] });

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setBusy(true);
    try {
      await adminApi.createUser(formState);
      await refresh();
      setCreateOpen(false);
      setFormState({
        email: "",
        first_name: "",
        last_name: "",
        phone: "",
        role_code: "OFFICE_MANAGER",
      });
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Création impossible.");
    } finally {
      setBusy(false);
    }
  };

  const handleRoleChange = async (target: ManagedUserItem, newRole: RoleCode) => {
    setErrorMsg(null);
    try {
      await adminApi.updateUser(target.id, { role_code: newRole });
      await refresh();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Changement de rôle refusé.");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">Utilisateurs & Rôles</h1>
        <button
          type="button"
          onClick={() => setCreateOpen(true)}
          className="inline-flex items-center gap-2 rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white hover:bg-brand-800"
        >
          <Plus className="h-4 w-4" />
          <span>Créer OM / Admin</span>
        </button>
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
          {errorMsg}
        </div>
      )}

      <div className="flex items-center gap-3 rounded-lg border border-slate-200 bg-white p-4">
        <label className="text-sm font-medium text-slate-700">Filtrer par rôle :</label>
        <select
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.target.value)}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">Tous</option>
          <option value="ADMIN">Administrateur</option>
          <option value="OFFICE_MANAGER">Office Manager</option>
          <option value="INTERN">Stagiaire</option>
        </select>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white shadow-xs overflow-x-auto">
        {usersQuery.isLoading ? (
          <div className="p-6 text-sm text-slate-500">Chargement...</div>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Utilisateur</th>
                <th className="px-4 py-3">Rôle</th>
                <th className="px-4 py-3">MFA</th>
                <th className="px-4 py-3">État</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(usersQuery.data?.results ?? []).map((u) => {
                const isSelf = u.id === currentUser?.id;
                return (
                  <tr key={u.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-900">
                        {u.first_name} {u.last_name} {isSelf && "(Vous)"}
                      </p>
                      <p className="text-xs text-slate-500">{u.email}</p>
                    </td>
                    <td className="px-4 py-3">
                      <select
                        disabled={isSelf}
                        value={u.role_code}
                        onChange={(e) => handleRoleChange(u, e.target.value as RoleCode)}
                        className="rounded border border-slate-300 bg-white px-2 py-1 text-xs disabled:bg-slate-100"
                      >
                        <option value="INTERN">Stagiaire</option>
                        <option value="OFFICE_MANAGER">Office Manager</option>
                        <option value="ADMIN">Administrateur</option>
                      </select>
                    </td>
                    <td className="px-4 py-3 text-xs">
                      {u.mfa_enabled ? (
                        <span className="inline-flex items-center gap-1 text-emerald-700 font-medium">
                          <ShieldCheck className="h-3.5 w-3.5" /> Actif
                        </span>
                      ) : (
                        <span className="text-slate-400">Non configuré</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          u.is_active
                            ? "bg-emerald-50 text-emerald-800"
                            : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {u.is_active ? "Actif" : "Désactivé"}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      {!isSelf && u.is_active && (
                        <button
                          type="button"
                          onClick={() => setDeactivateTarget(u)}
                          className="inline-flex items-center gap-1 rounded border border-red-200 px-2.5 py-1 text-xs font-medium text-red-700 hover:bg-red-50"
                        >
                          <UserX className="h-3.5 w-3.5" />
                          <span>Désactiver</span>
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {createOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-md rounded-lg border border-slate-200 bg-white p-6 shadow-lg">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-900">Nouvel utilisateur</h2>
              <button
                type="button"
                onClick={() => setCreateOpen(false)}
                className="rounded p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleCreate} className="mt-4 space-y-3">
              <div>
                <label className="block text-sm font-medium text-slate-700">Email *</label>
                <input
                  type="email"
                  required
                  value={formState.email}
                  onChange={(e) => setFormState({ ...formState, email: e.target.value })}
                  className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-slate-700">Prénom *</label>
                  <input
                    required
                    value={formState.first_name}
                    onChange={(e) => setFormState({ ...formState, first_name: e.target.value })}
                    className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Nom *</label>
                  <input
                    required
                    value={formState.last_name}
                    onChange={(e) => setFormState({ ...formState, last_name: e.target.value })}
                    className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">Rôle *</label>
                <select
                  value={formState.role_code}
                  onChange={(e) =>
                    setFormState({ ...formState, role_code: e.target.value as RoleCode })
                  }
                  className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="OFFICE_MANAGER">Office Manager</option>
                  <option value="ADMIN">Administrateur</option>
                  <option value="INTERN">Stagiaire</option>
                </select>
              </div>
              <div className="mt-4 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setCreateOpen(false)}
                  className="rounded-md border border-slate-300 px-3 py-2 text-sm"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  disabled={busy}
                  className="rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white"
                >
                  {busy ? "Création..." : "Créer"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmModal
        open={deactivateTarget !== null}
        title="Désactiver le compte"
        description={`Confirmez-vous la désactivation immédiate de ${deactivateTarget?.email ?? ""} ? Ses sessions actives seront révoquées.`}
        confirmLabel="Désactiver"
        confirmTone="danger"
        isSubmitting={busy}
        onCancel={() => setDeactivateTarget(null)}
        onConfirm={async () => {
          if (!deactivateTarget) return;
          setBusy(true);
          setErrorMsg(null);
          try {
            await adminApi.deactivateUser(deactivateTarget.id);
            await refresh();
            setDeactivateTarget(null);
          } catch (err) {
            setErrorMsg(err instanceof ApiError ? err.message : "Désactivation impossible.");
            setDeactivateTarget(null);
          } finally {
            setBusy(false);
          }
        }}
      />
    </div>
  );
}
