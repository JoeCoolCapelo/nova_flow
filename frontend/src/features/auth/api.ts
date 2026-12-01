import { apiRequest } from "@/shared/api/client";
import type { CurrentUser, LoginResponse, MfaSetupResponse } from "./types";

export const authApi = {
  ensureCsrf: () => apiRequest<{ csrfToken: string }>("/auth/csrf/"),

  me: () => apiRequest<CurrentUser>("/auth/me/"),

  login: (payload: { email: string; password: string }) =>
    apiRequest<LoginResponse>("/auth/login/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  setupMfa: (challengeToken: string) =>
    apiRequest<MfaSetupResponse>("/auth/mfa/setup/", {
      method: "POST",
      body: JSON.stringify({ challenge_token: challengeToken }),
    }),

  confirmMfaSetup: (payload: { challenge_token: string; code: string }) =>
    apiRequest<{ status: string }>("/auth/mfa/setup/confirm/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  verifyMfa: (payload: { challenge_token: string; code: string }) =>
    apiRequest<{ status: string }>("/auth/mfa/verify/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  logout: () =>
    apiRequest<{ status: string }>("/auth/logout/", {
      method: "POST",
    }),
};
