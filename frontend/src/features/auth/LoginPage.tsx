import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Lock, ShieldCheck, AlertCircle } from "lucide-react";
import { ApiError } from "@/shared/api/client";
import { authApi } from "./api";
import { getHomePathForRole, useAuth } from "./AuthContext";

const loginSchema = z.object({
  email: z.string().email("Adresse email professionnelle invalide."),
  password: z.string().min(1, "Veuillez saisir votre mot de passe."),
});

const mfaSchema = z.object({
  code: z
    .string()
    .trim()
    .regex(/^\d{6}$/, "Le code TOTP doit contenir exactement 6 chiffres."),
});

type LoginFormValues = z.infer<typeof loginSchema>;
type MfaFormValues = z.infer<typeof mfaSchema>;

export function LoginPage() {
  const navigate = useNavigate();
  const { refetchUser } = useAuth();
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [mfaStep, setMfaStep] = useState<
    | { mode: "none" }
    | { mode: "verify"; challengeToken: string }
    | { mode: "setup"; challengeToken: string; secret: string; uri: string }
  >({ mode: "none" });

  const loginForm = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const mfaForm = useForm<MfaFormValues>({
    resolver: zodResolver(mfaSchema),
  });

  const onLoginSubmit = async (values: LoginFormValues) => {
    setErrorMessage(null);
    try {
      await authApi.ensureCsrf();
      const res = await authApi.login(values);

      if (res.status === "authenticated") {
        await refetchUser();
        navigate(getHomePathForRole(res.user.role.code), { replace: true });
        return;
      }

      if (res.status === "mfa_setup_required") {
        const setupData = await authApi.setupMfa(res.challenge_token);
        setMfaStep({
          mode: "setup",
          challengeToken: res.challenge_token,
          secret: setupData.secret,
          uri: setupData.provisioning_uri,
        });
        return;
      }

      setMfaStep({ mode: "verify", challengeToken: res.challenge_token });
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 423) {
          setErrorMessage(
            "Compte temporairement verrouillé suite à plusieurs tentatives échouées. Réessayez plus tard.",
          );
        } else if (err.status === 429) {
          setErrorMessage("Trop de tentatives. Veuillez patienter une minute.");
        } else {
          setErrorMessage("Identifiants invalides.");
        }
      } else {
        setErrorMessage("Erreur réseau. Veuillez réessayer.");
      }
    }
  };

  const onMfaSubmit = async (values: MfaFormValues) => {
    if (mfaStep.mode === "none") return;
    setErrorMessage(null);
    try {
      if (mfaStep.mode === "setup") {
        await authApi.confirmMfaSetup({
          challenge_token: mfaStep.challengeToken,
          code: values.code,
        });
      } else {
        await authApi.verifyMfa({
          challenge_token: mfaStep.challengeToken,
          code: values.code,
        });
      }
      await refetchUser();
      const me = await authApi.me();
      navigate(getHomePathForRole(me.role.code), { replace: true });
    } catch {
      setErrorMessage("Code TOTP invalide ou expiré.");
    }
  };

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-12">
      <section className="w-full max-w-md rounded-lg border border-slate-200 bg-white p-8 shadow-xs">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-lg bg-brand-900 text-white">
            {mfaStep.mode === "none" ? <Lock className="h-5 w-5" /> : <ShieldCheck className="h-5 w-5" />}
          </div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">NOVATEC FLOW</h1>
          <p className="mt-1 text-sm text-slate-600">
            Plateforme de gestion interne des stagiaires
          </p>
        </div>

        {errorMessage && (
          <div
            role="alert"
            className="mb-5 flex items-start gap-2.5 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}

        {mfaStep.mode === "none" ? (
          <form onSubmit={loginForm.handleSubmit(onLoginSubmit)} className="space-y-4" noValidate>
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-slate-700">
                Email professionnel
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20"
                {...loginForm.register("email")}
              />
              {loginForm.formState.errors.email && (
                <p className="mt-1 text-xs text-red-700">{loginForm.formState.errors.email.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-slate-700">
                Mot de passe
              </label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20"
                {...loginForm.register("password")}
              />
              {loginForm.formState.errors.password && (
                <p className="mt-1 text-xs text-red-700">
                  {loginForm.formState.errors.password.message}
                </p>
              )}
            </div>

            <button
              type="submit"
              disabled={loginForm.formState.isSubmitting}
              className="w-full rounded-md bg-brand-900 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-brand-800 disabled:opacity-60"
            >
              {loginForm.formState.isSubmitting ? "Connexion..." : "Se connecter"}
            </button>
            <div className="text-center text-xs">
              <Link to="/reset-password" className="text-brand-600 hover:underline">
                Mot de passe oublié ?
              </Link>
            </div>
          </form>
        ) : (
          <form onSubmit={mfaForm.handleSubmit(onMfaSubmit)} className="space-y-4" noValidate>
            {mfaStep.mode === "setup" && (
              <div className="rounded-md border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                <p className="font-semibold text-slate-900">Configuration MFA obligatoire</p>
                <p className="mt-1">
                  Ajoutez cette clé secrète dans votre application Authenticator (Google Authenticator,
                  Authy, 1Password) :
                </p>
                <p className="mt-2 select-all rounded bg-white p-2 font-mono text-xs font-semibold text-slate-900 border border-slate-200">
                  {mfaStep.secret}
                </p>
              </div>
            )}

            <div>
              <label htmlFor="totp-code" className="block text-sm font-medium text-slate-700">
                Code TOTP à 6 chiffres
              </label>
              <input
                id="totp-code"
                type="text"
                inputMode="numeric"
                maxLength={6}
                autoComplete="one-time-code"
                placeholder="000000"
                className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-center font-mono text-lg tracking-widest text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20"
                {...mfaForm.register("code")}
              />
              {mfaForm.formState.errors.code && (
                <p className="mt-1 text-xs text-red-700">{mfaForm.formState.errors.code.message}</p>
              )}
            </div>

            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => {
                  setMfaStep({ mode: "none" });
                  setErrorMessage(null);
                }}
                className="rounded-md border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Retour
              </button>
              <button
                type="submit"
                disabled={mfaForm.formState.isSubmitting}
                className="flex-1 rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white hover:bg-brand-800 disabled:opacity-60"
              >
                {mfaForm.formState.isSubmitting ? "Vérification..." : "Valider et accéder"}
              </button>
            </div>
          </form>
        )}
      </section>
    </main>
  );
}
