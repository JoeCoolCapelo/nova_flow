import { useState } from "react";
import { useParams } from "react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/features/auth/AuthContext";
import { ApiError } from "@/shared/api/client";
import { ConfirmModal } from "@/shared/ui/ConfirmModal";
import { StatusBadge } from "@/shared/ui/StatusBadge";
import { internsApi } from "./api";

export function InternDetailPage() {
  const { id = "" } = useParams();
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [datesOpen, setDatesOpen] = useState(false);
  const [newEndDate, setNewEndDate] = useState("");
  const [dateReason, setDateReason] = useState("");
  const [overrideModalOpen, setOverrideModalOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const internQuery = useQuery({
    queryKey: ["interns", "detail", id],
    queryFn: () => internsApi.getIntern(id),
  });

  const checklistQuery = useQuery({
    queryKey: ["interns", "checklist", id],
    queryFn: () => internsApi.listChecklist(id),
  });

  const refresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ["interns"] });
    await queryClient.invalidateQueries({ queryKey: ["reporting"] });
  };

  const runAction = async (fn: () => Promise<unknown>) => {
    setErrorMsg(null);
    setBusy(true);
    try {
      await fn();
      await refresh();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Erreur opération.");
    } finally {
      setBusy(false);
    }
  };

  if (internQuery.isLoading) return <div className="text-sm text-slate-600">Chargement...</div>;
  if (internQuery.isError || !internQuery.data) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-800">
        Fiche stagiaire introuvable.
      </div>
    );
  }

  const intern = internQuery.data;
  const arrivalItems = (checklistQuery.data ?? []).filter((i) => i.checklist_type === "ARRIVAL");
  const exitItems = (checklistQuery.data ?? []).filter((i) => i.checklist_type === "EXIT");

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-6 shadow-xs sm:flex-row sm:items-start sm:justify-between">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold text-slate-900">
              {intern.first_name} {intern.last_name}
            </h1>
            <StatusBadge status={intern.status} />
          </div>
          <p className="mt-1 text-sm text-slate-600">
            {intern.email} • {intern.department_name} • {intern.school} ({intern.field_of_study})
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Du {intern.start_date} au {intern.planned_end_date} • Tuteur : {intern.tutor_name}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {intern.status !== "COMPLETED" && (
            <>
              <button
                type="button"
                onClick={() => {
                  setNewEndDate(intern.planned_end_date);
                  setDatesOpen(true);
                }}
                className="rounded-md border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Prolonger / Sortie anticipée
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => runAction(() => internsApi.completeInternship(intern.id))}
                className="rounded-md bg-brand-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-brand-800"
              >
                Clôturer le stage (Terminé)
              </button>
              {user?.role.code === "ADMIN" && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => setOverrideModalOpen(true)}
                  className="rounded-md border border-amber-300 bg-amber-50 px-3.5 py-2 text-sm font-medium text-amber-900 hover:bg-amber-100"
                >
                  Clôturer par dérogation
                </button>
              )}
            </>
          )}
          {intern.status === "COMPLETED" && !intern.certificate_issued_at && (
            <button
              type="button"
              disabled={busy}
              onClick={() => runAction(() => internsApi.issueCertificate(intern.id))}
              className="rounded-md bg-emerald-700 px-3.5 py-2 text-sm font-medium text-white hover:bg-emerald-800"
            >
              Émettre l&apos;attestation
            </button>
          )}
        </div>
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
          {errorMsg}
        </div>
      )}

      {datesOpen && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            runAction(async () => {
              await internsApi.extendOrTerminate(intern.id, {
                planned_end_date: newEndDate,
                reason: dateReason,
              });
              setDatesOpen(false);
              setDateReason("");
            });
          }}
          className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs space-y-4"
        >
          <h2 className="text-base font-semibold text-slate-900">
            Modifier la date de fin prévue (RG-04)
          </h2>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-slate-700">Nouvelle fin prévue</label>
              <input
                type="date"
                required
                value={newEndDate}
                onChange={(e) => setNewEndDate(e.target.value)}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">Motif obligatoire *</label>
              <input
                required
                value={dateReason}
                onChange={(e) => setDateReason(e.target.value)}
                placeholder="Ex. Prolongation projet client"
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setDatesOpen(false)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            >
              Annuler
            </button>
            <button
              type="submit"
              disabled={busy}
              className="rounded-md bg-brand-900 px-4 py-1.5 text-sm font-medium text-white"
            >
              Enregistrer
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {[
          { title: "Checklist d'arrivée", items: arrivalItems },
          { title: "Checklist de sortie (RG-06)", items: exitItems },
        ].map((group) => (
          <section
            key={group.title}
            className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs"
          >
            <h2 className="text-base font-semibold text-slate-900">{group.title}</h2>
            <ul className="mt-4 space-y-3">
              {group.items.map((item) => (
                <li
                  key={item.id}
                  className="flex items-start justify-between gap-3 rounded-md border border-slate-100 p-3"
                >
                  <label className="flex items-start gap-2.5 text-sm text-slate-800 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={item.is_completed}
                      disabled={busy}
                      onChange={(e) =>
                        runAction(() =>
                          internsApi.toggleChecklistItem(intern.id, item.id, e.target.checked),
                        )
                      }
                      className="mt-0.5 h-4 w-4 rounded border-slate-300 text-brand-900"
                    />
                    <span className={item.is_completed ? "line-through text-slate-500" : ""}>
                      {item.label}
                    </span>
                  </label>
                  {item.completed_by_name && (
                    <span className="text-xs text-slate-500">{item.completed_by_name}</span>
                  )}
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>

      <ConfirmModal
        open={overrideModalOpen}
        title="Clôturer par dérogation administrative"
        description="Cette action contourne une checklist incomplète ou un matériel non restitué et sera notifiée et journalisée."
        confirmLabel="Appliquer la dérogation"
        confirmTone="danger"
        requireReason
        reasonLabel="Motif de la dérogation"
        isSubmitting={busy}
        onCancel={() => setOverrideModalOpen(false)}
        onConfirm={async (reason) => {
          await runAction(() => internsApi.completeInternship(intern.id, reason));
          setOverrideModalOpen(false);
        }}
      />
    </div>
  );
}
