import { useState } from "react";
import { X } from "lucide-react";

interface ConfirmModalProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel: string;
  confirmTone?: "primary" | "danger";
  requireReason?: boolean;
  reasonLabel?: string;
  reasonPlaceholder?: string;
  isSubmitting?: boolean;
  onCancel: () => void;
  onConfirm: (reason: string) => Promise<void> | void;
}

export function ConfirmModal({
  open,
  title,
  description,
  confirmLabel,
  confirmTone = "primary",
  requireReason = false,
  reasonLabel = "Motif / Commentaire",
  reasonPlaceholder = "Précisez votre justification...",
  isSubmitting = false,
  onCancel,
  onConfirm,
}: ConfirmModalProps) {
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async () => {
    if (requireReason && !reason.trim()) {
      setError("Ce champ est obligatoire.");
      return;
    }
    setError(null);
    await onConfirm(reason.trim());
    setReason("");
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-modal-title"
    >
      <div className="w-full max-w-md rounded-lg border border-slate-200 bg-white p-6 shadow-lg">
        <div className="flex items-start justify-between gap-4">
          <h2 id="confirm-modal-title" className="text-lg font-semibold text-slate-900">
            {title}
          </h2>
          <button
            type="button"
            onClick={onCancel}
            className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            aria-label="Fermer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="mt-2 text-sm text-slate-600">{description}</p>

        {requireReason && (
          <div className="mt-4">
            <label className="block text-sm font-medium text-slate-700">
              {reasonLabel} <span className="text-red-600">*</span>
            </label>
            <textarea
              rows={3}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder={reasonPlaceholder}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20"
            />
            {error && <p className="mt-1 text-xs text-red-700">{error}</p>}
          </div>
        )}

        <div className="mt-6 flex justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Annuler
          </button>
          <button
            type="button"
            disabled={isSubmitting}
            onClick={handleSubmit}
            className={`rounded-md px-4 py-2 text-sm font-medium text-white disabled:opacity-60 ${
              confirmTone === "danger"
                ? "bg-red-700 hover:bg-red-800"
                : "bg-brand-900 hover:bg-brand-800"
            }`}
          >
            {isSubmitting ? "Traitement..." : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
