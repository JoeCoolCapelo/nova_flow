import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { apiRequest, ApiError } from "@/shared/api/client";

export function PasswordResetPage({ mode = "reset" }: { mode?: "reset" | "invite" }) {
  const [searchParams] = useSearchParams();
  const tokenFromUrl = searchParams.get("token") ?? "";

  const [email, setEmail] = useState("");
  const [token, setToken] = useState(tokenFromUrl);
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const hasToken = token.trim().length > 0 || mode === "invite";

  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    try {
      const res = await apiRequest<{ detail: string }>("/auth/password/reset-request/", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setMessage(res.detail);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Erreur.");
    }
  };

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    const endpoint =
      mode === "invite" ? "/auth/invitations/accept/" : "/auth/password/reset-confirm/";
    try {
      const res = await apiRequest<{ detail: string }>(endpoint, {
        method: "POST",
        body: JSON.stringify({ token, new_password: newPassword }),
      });
      setMessage(res.detail);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Jeton invalide ou mot de passe trop faible.");
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
      <section className="w-full max-w-md rounded-lg border border-slate-200 bg-white p-8 shadow-xs space-y-5">
        <h1 className="text-xl font-semibold text-slate-900">
          {mode === "invite" ? "Activer votre compte stagiaire" : "Réinitialisation du mot de passe"}
        </h1>

        {message && (
          <div className="rounded-md border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">
            {message}
          </div>
        )}
        {errorMsg && (
          <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
            {errorMsg}
          </div>
        )}

        {!hasToken ? (
          <form onSubmit={handleRequestReset} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700">Email professionnel</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              className="w-full rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white"
            >
              Envoyer le lien (30 min)
            </button>
          </form>
        ) : (
          <form onSubmit={handleConfirm} className="space-y-4">
            {!tokenFromUrl && (
              <div>
                <label className="block text-sm font-medium text-slate-700">Jeton reçu</label>
                <input
                  required
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 font-mono text-xs"
                />
              </div>
            )}
            <div>
              <label className="block text-sm font-medium text-slate-700">
                Nouveau mot de passe (12 caractères minimum)
              </label>
              <input
                type="password"
                required
                minLength={12}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              className="w-full rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white"
            >
              Valider le mot de passe
            </button>
          </form>
        )}

        <div className="text-center text-sm">
          <Link to="/login" className="text-brand-600 hover:underline">
            Retour à la connexion
          </Link>
        </div>
      </section>
    </main>
  );
}
