import { useState } from "react";
import { useNavigate, useParams } from "react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Paperclip, Send } from "lucide-react";
import { ApiError } from "@/shared/api/client";
import { ConfirmModal } from "@/shared/ui/ConfirmModal";
import { PriorityBadge, StatusBadge } from "@/shared/ui/StatusBadge";
import { requestsApi } from "./api";

export function RequestDetailPage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [commentBody, setCommentBody] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [reopenModalOpen, setReopenModalOpen] = useState(false);
  const [cancelModalOpen, setCancelModalOpen] = useState(false);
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

  const refreshAll = async () => {
    await queryClient.invalidateQueries({ queryKey: ["requests"] });
    await queryClient.invalidateQueries({ queryKey: ["reporting"] });
  };

  const handleAction = async (fn: () => Promise<unknown>) => {
    setErrorMessage(null);
    setBusy(true);
    try {
      await fn();
      await refreshAll();
    } catch (err) {
      setErrorMessage(err instanceof ApiError ? err.message : "Erreur lors de l'opération.");
    } finally {
      setBusy(false);
    }
  };

  const handleDownload = async (attId: string) => {
    try {
      const { download_url } = await requestsApi.getAttachmentDownloadUrl(attId);
      window.open(download_url, "_blank", "noopener,noreferrer");
    } catch (err) {
      setErrorMessage(err instanceof ApiError ? err.message : "Téléchargement impossible.");
    }
  };

  if (reqQuery.isLoading) {
    return <div className="text-sm text-slate-600">Chargement de la demande...</div>;
  }

  if (reqQuery.isError || !reqQuery.data) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-800">
        Demande introuvable ou accès refusé.
      </div>
    );
  }

  const req = reqQuery.data;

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
            {req.request_type_name} • Créée le{" "}
            {new Date(req.created_at).toLocaleDateString("fr-FR")}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {req.status === "DRAFT" && (
            <>
              <button
                type="button"
                disabled={busy}
                onClick={() => handleAction(() => requestsApi.submitRequest(req.id))}
                className="rounded-md bg-brand-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-brand-800"
              >
                Soumettre
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() =>
                  handleAction(async () => {
                    await requestsApi.deleteDraft(req.id);
                    navigate("/requests/mine");
                  })
                }
                className="rounded-md border border-red-300 px-3.5 py-2 text-sm font-medium text-red-700 hover:bg-red-50"
              >
                Supprimer brouillon
              </button>
            </>
          )}

          {req.status === "INFO_REQUESTED" && (
            <button
              type="button"
              disabled={busy}
              onClick={() => handleAction(() => requestsApi.submitRequest(req.id))}
              className="rounded-md bg-brand-900 px-3.5 py-2 text-sm font-medium text-white hover:bg-brand-800"
            >
              Renvoyer après réponse
            </button>
          )}

          {["SUBMITTED", "INFO_REQUESTED"].includes(req.status) && (
            <button
              type="button"
              disabled={busy}
              onClick={() => setCancelModalOpen(true)}
              className="rounded-md border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Annuler la demande
            </button>
          )}

          {req.status === "RESOLVED" && (
            <>
              <button
                type="button"
                disabled={busy}
                onClick={() =>
                  handleAction(() =>
                    requestsApi.transitionRequest(req.id, { to_status: "CLOSED" }),
                  )
                }
                className="rounded-md bg-emerald-700 px-3.5 py-2 text-sm font-medium text-white hover:bg-emerald-800"
              >
                Confirmer la résolution
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => setReopenModalOpen(true)}
                className="rounded-md border border-red-300 px-3.5 py-2 text-sm font-medium text-red-700 hover:bg-red-50"
              >
                Rouvrir l&apos;incident
              </button>
            </>
          )}
        </div>
      </div>

      {errorMessage && (
        <div role="alert" className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
          {errorMessage}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-base font-semibold text-slate-900">Description & détails</h2>
            <p className="mt-2 whitespace-pre-line text-sm text-slate-700">{req.description}</p>
            <dl className="mt-4 grid grid-cols-1 gap-3 border-t border-slate-100 pt-4 sm:grid-cols-2">
              {Object.entries(req.data).map(([k, v]) => (
                <div key={k}>
                  <dt className="text-xs font-medium uppercase text-slate-500">{k}</dt>
                  <dd className="mt-0.5 text-sm text-slate-900">{String(v)}</dd>
                </div>
              ))}
            </dl>
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-base font-semibold text-slate-900">Pièces jointes</h2>
            {!attachmentsQuery.data || attachmentsQuery.data.length === 0 ? (
              <p className="mt-2 text-sm text-slate-500">Aucune pièce jointe.</p>
            ) : (
              <ul className="mt-3 divide-y divide-slate-100">
                {attachmentsQuery.data.map((att) => (
                  <li key={att.id} className="flex items-center justify-between py-2.5 text-sm">
                    <div className="flex items-center gap-2">
                      <Paperclip className="h-4 w-4 text-slate-400" />
                      <span className="font-medium text-slate-800">{att.original_filename}</span>
                      <span className="text-xs text-slate-500">
                        ({(att.size_bytes / 1024).toFixed(0)} Ko)
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDownload(att.id)}
                      className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      <Download className="h-3.5 w-3.5" />
                      <span>Télécharger</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-base font-semibold text-slate-900">Commentaires</h2>
            <div className="mt-3 space-y-3">
              {(commentsQuery.data ?? []).map((c) => (
                <div key={c.id} className="rounded-md border border-slate-100 bg-slate-50 p-3">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span className="font-semibold text-slate-800">{c.author_name}</span>
                    <span>{new Date(c.created_at).toLocaleString("fr-FR")}</span>
                  </div>
                  <p className="mt-1 text-sm text-slate-800">{c.body}</p>
                </div>
              ))}
            </div>

            {!["CLOSED", "CANCELLED"].includes(req.status) && (
              <div className="mt-4 flex gap-2">
                <input
                  type="text"
                  value={commentBody}
                  onChange={(e) => setCommentBody(e.target.value)}
                  placeholder="Ajouter un commentaire..."
                  className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm"
                />
                <button
                  type="button"
                  disabled={busy || !commentBody.trim()}
                  onClick={() =>
                    handleAction(async () => {
                      await requestsApi.addComment(req.id, { body: commentBody });
                      setCommentBody("");
                    })
                  }
                  className="inline-flex items-center gap-1.5 rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white hover:bg-brand-800 disabled:opacity-60"
                >
                  <Send className="h-4 w-4" />
                  <span>Envoyer</span>
                </button>
              </div>
            )}
          </section>
        </div>

        <aside className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">Historique des statuts</h2>
          <ol className="mt-4 space-y-4">
            {(historyQuery.data ?? []).map((h) => (
              <li key={h.id} className="border-l-2 border-brand-600 pl-3 text-sm">
                <div className="flex items-center gap-2">
                  <StatusBadge status={h.to_status} />
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  Par {h.actor_name} • {new Date(h.created_at).toLocaleString("fr-FR")}
                </p>
                {h.comment_or_reason && (
                  <p className="mt-1 text-xs text-slate-700">{h.comment_or_reason}</p>
                )}
              </li>
            ))}
          </ol>
        </aside>
      </div>

      <ConfirmModal
        open={cancelModalOpen}
        title="Annuler cette demande"
        description="Cette action mettra fin au traitement de votre demande."
        confirmLabel="Confirmer l'annulation"
        confirmTone="danger"
        isSubmitting={busy}
        onCancel={() => setCancelModalOpen(false)}
        onConfirm={async () => {
          await handleAction(() =>
            requestsApi.transitionRequest(req.id, { to_status: "CANCELLED" }),
          );
          setCancelModalOpen(false);
        }}
      />

      <ConfirmModal
        open={reopenModalOpen}
        title="Rouvrir l'incident"
        description="Indiquez pourquoi le problème persiste (commentaire obligatoire RG-37)."
        confirmLabel="Rouvrir l'incident"
        confirmTone="danger"
        requireReason
        reasonLabel="Motif de réouverture"
        isSubmitting={busy}
        onCancel={() => setReopenModalOpen(false)}
        onConfirm={async (comment) => {
          await handleAction(() =>
            requestsApi.transitionRequest(req.id, {
              to_status: "IN_PROGRESS",
              comment,
            }),
          );
          setReopenModalOpen(false);
        }}
      />
    </div>
  );
}
