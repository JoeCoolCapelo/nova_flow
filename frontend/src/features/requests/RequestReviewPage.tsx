import { useState } from "react";
import { useParams } from "react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Paperclip } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import { ApiError } from "@/shared/api/client";
import { ConfirmModal } from "@/shared/ui/ConfirmModal";
import { PriorityBadge, StatusBadge } from "@/shared/ui/StatusBadge";
import { requestsApi } from "./api";

export function RequestReviewPage() {
  const { id = "" } = useParams();
  const { user } = useAuth();
  const queryClient = useQueryClient();

  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [noteBody, setNoteBody] = useState("");
  const [isInternalNote, setIsInternalNote] = useState(true);
  const [modal, setModal] = useState<
    | null
    | { type: "reject" | "info" | "resolve" | "cancel_approved" | "override" }
  >(null);
  const [transmitOpen, setTransmitOpen] = useState(false);
  const [txServiceId, setTxServiceId] = useState("");
  const [txContactName, setTxContactName] = useState("");
  const [txContactEmail, setTxContactEmail] = useState("");
  const [busy, setBusy] = useState(false);

  const reqQuery = useQuery({
    queryKey: ["requests", "detail", id],
    queryFn: () => requestsApi.getRequest(id),
  });
  const commentsQuery = useQuery({
    queryKey: ["requests", "comments", id],
    queryFn: () => requestsApi.listComments(id),
  });
  const historyQuery = useQuery({
    queryKey: ["requests", "history", id],
    queryFn: () => requestsApi.listHistory(id),
  });
  const attachmentsQuery = useQuery({
    queryKey: ["requests", "attachments", id],
    queryFn: () => requestsApi.listAttachments(id),
  });
  const servicesQuery = useQuery({
    queryKey: ["services"],
    queryFn: requestsApi.listServices,
  });

  const refreshAll = async () => {
    await queryClient.invalidateQueries({ queryKey: ["requests"] });
    await queryClient.invalidateQueries({ queryKey: ["reporting"] });
  };

  const runAction = async (fn: () => Promise<unknown>) => {
    setErrorMsg(null);
    setBusy(true);
    try {
      await fn();
      await refreshAll();
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Erreur de traitement.");
    } finally {
      setBusy(false);
    }
  };

  if (reqQuery.isLoading) return <div className="text-sm text-slate-600">Chargement...</div>;
  if (reqQuery.isError || !reqQuery.data) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-800">
        Demande introuvable.
      </div>
    );
  }

  const req = reqQuery.data;
  const isOwnRequest = req.requester_id === user?.id;
  const isAdmin = user?.role.code === "ADMIN";
  const isNominalHandler =
    !isOwnRequest &&
    ((user?.role.code === "OFFICE_MANAGER" && req.requester_role === "INTERN") ||
      (isAdmin && req.requester_role !== "INTERN"));
  const isAssignedToMe = req.assigned_handler_id === user?.id;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-6 shadow-xs sm:flex-row sm:items-start sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-sm font-semibold text-slate-500">
              {req.reference_number}
            </span>
            <StatusBadge status={req.status} />
            <PriorityBadge priority={req.priority} />
          </div>
          <h1 className="mt-2 text-xl font-semibold text-slate-900">{req.title}</h1>
          <p className="mt-1 text-sm text-slate-600">
            Demandeur : {req.requester_name} • {req.request_type_name}
            {req.assigned_handler_name && ` • Pris en charge par ${req.assigned_handler_name}`}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {req.status === "SUBMITTED" && isNominalHandler && (
            <button
              type="button"
              disabled={busy}
              onClick={() => runAction(() => requestsApi.takeCharge(req.id))}
              className="rounded-md bg-brand-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-brand-800"
            >
              Prendre en charge
            </button>
          )}

          {req.status === "IN_PROGRESS" && isNominalHandler && isAssignedToMe && !req.is_incident && (
            <>
              <button
                type="button"
                disabled={busy}
                onClick={() =>
                  runAction(() =>
                    requestsApi.transitionRequest(req.id, { to_status: "APPROVED" }),
                  )
                }
                className="rounded-md bg-emerald-700 px-3.5 py-2 text-sm font-medium text-white hover:bg-emerald-800"
              >
                Approuver
              </button>
              <button
                type="button"
                onClick={() => setModal({ type: "info" })}
                className="rounded-md border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Demander info
              </button>
              <button
                type="button"
                onClick={() => setModal({ type: "reject" })}
                className="rounded-md border border-red-300 px-3.5 py-2 text-sm font-medium text-red-700 hover:bg-red-50"
              >
                Rejeter
              </button>
            </>
          )}

          {req.is_incident &&
            ["IN_PROGRESS", "TRANSMITTED"].includes(req.status) &&
            isNominalHandler &&
            isAssignedToMe && (
              <>
                {req.status === "IN_PROGRESS" && (
                  <button
                    type="button"
                    onClick={() => setTransmitOpen(true)}
                    className="rounded-md border border-purple-300 bg-purple-50 px-3.5 py-2 text-sm font-medium text-purple-800 hover:bg-purple-100"
                  >
                    Transmettre à un service
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setModal({ type: "resolve" })}
                  className="rounded-md bg-emerald-700 px-3.5 py-2 text-sm font-medium text-white hover:bg-emerald-800"
                >
                  Marquer Résolu
                </button>
              </>
            )}

          {["APPROVED", "REJECTED"].includes(req.status) && isNominalHandler && (
            <>
              <button
                type="button"
                disabled={busy}
                onClick={() =>
                  runAction(() =>
                    requestsApi.transitionRequest(req.id, { to_status: "CLOSED" }),
                  )
                }
                className="rounded-md bg-brand-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-brand-800"
              >
                Clôturer
              </button>
              {req.status === "APPROVED" && (
                <button
                  type="button"
                  onClick={() => setModal({ type: "cancel_approved" })}
                  className="rounded-md border border-red-300 px-3.5 py-2 text-sm font-medium text-red-700 hover:bg-red-50"
                >
                  Annuler (motif)
                </button>
              )}
            </>
          )}

          {isAdmin &&
            !isOwnRequest &&
            req.requester_role === "INTERN" &&
            !["CLOSED", "CANCELLED"].includes(req.status) && (
              <button
                type="button"
                onClick={() => setModal({ type: "override" })}
                className="rounded-md border border-amber-300 bg-amber-50 px-3.5 py-2 text-sm font-medium text-amber-900 hover:bg-amber-100"
              >
                Dérogation Admin
              </button>
            )}
        </div>
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
          {errorMsg}
        </div>
      )}

      {transmitOpen && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            runAction(async () => {
              await requestsApi.transmitIncident(req.id, {
                service_team_id: txServiceId,
                contact_name: txContactName,
                contact_email: txContactEmail,
              });
              setTransmitOpen(false);
            });
          }}
          className="rounded-lg border border-purple-200 bg-white p-5 shadow-xs space-y-4"
        >
          <h2 className="text-base font-semibold text-slate-900">Transmettre l&apos;incident (RG-36)</h2>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label className="block text-sm font-medium text-slate-700">Service *</label>
              <select
                required
                value={txServiceId}
                onChange={(e) => setTxServiceId(e.target.value)}
                className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">Sélectionner...</option>
                {(servicesQuery.data ?? []).map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">Contact *</label>
              <input
                required
                value={txContactName}
                onChange={(e) => setTxContactName(e.target.value)}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700">Email contact</label>
              <input
                type="email"
                value={txContactEmail}
                onChange={(e) => setTxContactEmail(e.target.value)}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setTransmitOpen(false)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            >
              Annuler
            </button>
            <button
              type="submit"
              disabled={busy}
              className="rounded-md bg-brand-900 px-4 py-1.5 text-sm font-medium text-white"
            >
              Confirmer transmission
            </button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-base font-semibold text-slate-900">Détails de la demande</h2>
            <p className="mt-2 whitespace-pre-line text-sm text-slate-700">{req.description}</p>
            <dl className="mt-4 grid grid-cols-1 gap-3 border-t border-slate-100 pt-4 sm:grid-cols-2">
              {Object.entries(req.data).map(([k, v]) => (
                <div key={k}>
                  <dt className="text-xs font-medium uppercase text-slate-500">{k}</dt>
                  <dd className="mt-0.5 text-sm text-slate-900">{String(v)}</dd>
                </div>
              ))}
            </dl>

            {["APPROVED", "CLOSED"].includes(req.status) && !isOwnRequest && (
              <div className="mt-4 flex flex-wrap gap-3 border-t border-slate-100 pt-4">
                {req.payment_status === "TO_PAY" && (
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() =>
                      runAction(() => requestsApi.updatePaymentStatus(req.id, "PAID"))
                    }
                    className="rounded-md bg-emerald-700 px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Marquer payé (RG-32)
                  </button>
                )}
                {req.requires_asset_return && !req.asset_returned_at && (
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => runAction(() => requestsApi.markAssetReturned(req.id))}
                    className="rounded-md bg-brand-900 px-3 py-1.5 text-xs font-medium text-white"
                  >
                    Enregistrer restitution matériel (RG-33)
                  </button>
                )}
              </div>
            )}
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-base font-semibold text-slate-900">Pièces jointes</h2>
            {(attachmentsQuery.data ?? []).map((att) => (
              <div key={att.id} className="mt-2 flex items-center justify-between text-sm">
                <span className="flex items-center gap-2">
                  <Paperclip className="h-4 w-4 text-slate-400" />
                  {att.original_filename}
                </span>
                <button
                  type="button"
                  onClick={async () => {
                    const { download_url } = await requestsApi.getAttachmentDownloadUrl(att.id);
                    window.open(download_url, "_blank", "noopener,noreferrer");
                  }}
                  className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs"
                >
                  <Download className="h-3.5 w-3.5" />
                  <span>Télécharger</span>
                </button>
              </div>
            ))}
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-base font-semibold text-slate-900">Commentaires & notes internes</h2>
            <div className="mt-3 space-y-3">
              {(commentsQuery.data ?? []).map((c) => (
                <div
                  key={c.id}
                  className={`rounded-md border p-3 ${
                    c.is_internal
                      ? "border-amber-200 bg-amber-50/70"
                      : "border-slate-100 bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span className="font-semibold text-slate-800">
                      {c.author_name} {c.is_internal && "(Note interne)"}
                    </span>
                    <span>{new Date(c.created_at).toLocaleString("fr-FR")}</span>
                  </div>
                  <p className="mt-1 text-sm text-slate-800">{c.body}</p>
                </div>
              ))}
            </div>
            <div className="mt-4 space-y-2">
              <textarea
                rows={2}
                value={noteBody}
                onChange={(e) => setNoteBody(e.target.value)}
                placeholder="Saisir un commentaire ou une note interne..."
                className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              <div className="flex items-center justify-between">
                <label className="flex items-center gap-2 text-xs text-slate-700">
                  <input
                    type="checkbox"
                    checked={isInternalNote}
                    onChange={(e) => setIsInternalNote(e.target.checked)}
                  />
                  <span>Note interne (invisible du stagiaire RG-20)</span>
                </label>
                <button
                  type="button"
                  disabled={busy || !noteBody.trim()}
                  onClick={() =>
                    runAction(async () => {
                      await requestsApi.addComment(req.id, {
                        body: noteBody,
                        is_internal: isInternalNote,
                      });
                      setNoteBody("");
                    })
                  }
                  className="rounded-md bg-brand-900 px-3.5 py-1.5 text-sm font-medium text-white disabled:opacity-60"
                >
                  Publier
                </button>
              </div>
            </div>
          </section>
        </div>

        <aside className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">Historique</h2>
          <ol className="mt-4 space-y-3">
            {(historyQuery.data ?? []).map((h) => (
              <li key={h.id} className="border-l-2 border-brand-600 pl-3 text-xs">
                <StatusBadge status={h.to_status} />
                <p className="mt-1 text-slate-500">
                  {h.actor_name} • {new Date(h.created_at).toLocaleString("fr-FR")}
                </p>
                {h.comment_or_reason && <p className="mt-1 text-slate-700">{h.comment_or_reason}</p>}
              </li>
            ))}
          </ol>
        </aside>
      </div>

      {modal && (
        <ConfirmModal
          open
          title={
            modal.type === "reject"
              ? "Rejeter la demande"
              : modal.type === "info"
                ? "Demander une information"
                : modal.type === "resolve"
                  ? "Marquer l'incident résolu"
                  : modal.type === "cancel_approved"
                    ? "Annuler après approbation"
                    : "Dérogation administrative"
          }
          description="Saisissez le commentaire ou motif obligatoire qui sera tracé."
          confirmLabel="Confirmer"
          confirmTone={modal.type === "resolve" ? "primary" : "danger"}
          requireReason
          isSubmitting={busy}
          onCancel={() => setModal(null)}
          onConfirm={async (text) => {
            if (modal.type === "reject") {
              await runAction(() =>
                requestsApi.transitionRequest(req.id, { to_status: "REJECTED", comment: text }),
              );
            } else if (modal.type === "info") {
              await runAction(() =>
                requestsApi.transitionRequest(req.id, {
                  to_status: "INFO_REQUESTED",
                  comment: text,
                }),
              );
            } else if (modal.type === "resolve") {
              await runAction(() =>
                requestsApi.transitionRequest(req.id, { to_status: "RESOLVED", comment: text }),
              );
            } else if (modal.type === "cancel_approved") {
              await runAction(() =>
                requestsApi.transitionRequest(req.id, { to_status: "CANCELLED", reason: text }),
              );
            } else {
              await runAction(() =>
                requestsApi.adminOverride(req.id, { to_status: "APPROVED", reason: text }),
              );
            }
            setModal(null);
          }}
        />
      )}
    </div>
  );
}
