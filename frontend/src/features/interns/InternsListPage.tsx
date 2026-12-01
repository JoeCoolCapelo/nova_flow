import { useState } from "react";
import { Link } from "react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Search, X } from "lucide-react";
import { ApiError } from "@/shared/api/client";
import { StatusBadge } from "@/shared/ui/StatusBadge";
import { internsApi } from "./api";

export function InternsListPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [formState, setFormState] = useState({
    email: "",
    first_name: "",
    last_name: "",
    phone: "",
    department_id: "",
    school: "",
    field_of_study: "",
    tutor_name: "",
    start_date: "",
    planned_end_date: "",
  });

  const internsQuery = useQuery({
    queryKey: ["interns", "list", { search, status }],
    queryFn: () => internsApi.listInterns({ search, status }),
  });

  const deptsQuery = useQuery({
    queryKey: ["departments"],
    queryFn: internsApi.listDepartments,
  });

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    setSubmitting(true);
    try {
      await internsApi.createIntern(formState);
      await queryClient.invalidateQueries({ queryKey: ["interns"] });
      await queryClient.invalidateQueries({ queryKey: ["reporting"] });
      setCreateOpen(false);
      setFormState({
        email: "",
        first_name: "",
        last_name: "",
        phone: "",
        department_id: "",
        school: "",
        field_of_study: "",
        tutor_name: "",
        start_date: "",
        planned_end_date: "",
      });
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Erreur lors de la création.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">Stagiaires</h1>
        <button
          type="button"
          onClick={() => setCreateOpen(true)}
          className="inline-flex items-center gap-2 rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white hover:bg-brand-800"
        >
          <Plus className="h-4 w-4" />
          <span>Créer un stagiaire</span>
        </button>
      </div>

      <div className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Rechercher par nom, email ou école..."
            className="w-full rounded-md border border-slate-300 pl-9 pr-3 py-2 text-sm"
          />
        </div>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">Tous les statuts</option>
          <option value="UPCOMING">À venir</option>
          <option value="ACTIVE">En cours</option>
          <option value="COMPLETED">Terminé</option>
        </select>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white shadow-xs">
        {internsQuery.isLoading ? (
          <div className="p-6 text-sm text-slate-500">Chargement...</div>
        ) : !internsQuery.data || internsQuery.data.results.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">Aucun stagiaire trouvé.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Stagiaire</th>
                  <th className="px-4 py-3">École / Filière</th>
                  <th className="px-4 py-3">Département</th>
                  <th className="px-4 py-3">Période</th>
                  <th className="px-4 py-3">Statut</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {internsQuery.data.results.map((intern) => (
                  <tr key={intern.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <Link
                        to={`/om/interns/${intern.id}`}
                        className="font-medium text-brand-600 hover:underline"
                      >
                        {intern.first_name} {intern.last_name}
                      </Link>
                      <p className="text-xs text-slate-500">{intern.email}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-700">
                      {intern.school} • {intern.field_of_study}
                    </td>
                    <td className="px-4 py-3 text-slate-700">{intern.department_name}</td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-600">
                      {intern.start_date} → {intern.planned_end_date}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={intern.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {createOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-lg border border-slate-200 bg-white p-6 shadow-lg">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-900">Nouvelle fiche stagiaire</h2>
              <button
                type="button"
                onClick={() => setCreateOpen(false)}
                className="rounded p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {errorMsg && (
              <div className="mt-3 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
                {errorMsg}
              </div>
            )}

            <form onSubmit={handleCreate} className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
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
              <div>
                <label className="block text-sm font-medium text-slate-700">Téléphone</label>
                <input
                  value={formState.phone}
                  onChange={(e) => setFormState({ ...formState, phone: e.target.value })}
                  className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">Département *</label>
                <select
                  required
                  value={formState.department_id}
                  onChange={(e) => setFormState({ ...formState, department_id: e.target.value })}
                  className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="">Sélectionner...</option>
                  {(deptsQuery.data ?? []).map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">Tuteur *</label>
                <input
                  required
                  value={formState.tutor_name}
                  onChange={(e) => setFormState({ ...formState, tutor_name: e.target.value })}
                  className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">École *</label>
                <input
                  required
                  value={formState.school}
                  onChange={(e) => setFormState({ ...formState, school: e.target.value })}
                  className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">Filière *</label>
                <input
                  required
                  value={formState.field_of_study}
                  onChange={(e) => setFormState({ ...formState, field_of_study: e.target.value })}
                  className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">Date début *</label>
                <input
                  type="date"
                  required
                  value={formState.start_date}
                  onChange={(e) => setFormState({ ...formState, start_date: e.target.value })}
                  className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">Fin prévue *</label>
                <input
                  type="date"
                  required
                  value={formState.planned_end_date}
                  onChange={(e) => setFormState({ ...formState, planned_end_date: e.target.value })}
                  className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <div className="sm:col-span-2 mt-2 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setCreateOpen(false)}
                  className="rounded-md border border-slate-300 px-4 py-2 text-sm"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white hover:bg-brand-800 disabled:opacity-60"
                >
                  {submitting ? "Création..." : "Créer et inviter"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
