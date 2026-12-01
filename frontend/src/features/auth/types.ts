export type RoleCode = "INTERN" | "OFFICE_MANAGER" | "ADMIN";

export interface Role {
  id: string;
  code: RoleCode;
  name: string;
  description: string;
}

export interface CurrentUser {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone: string;
  role: Role;
  is_read_only: boolean;
  force_password_change: boolean;
  mfa_enabled: boolean;
  last_activity_at: string | null;
}

export type LoginResponse =
  | {
      status: "authenticated";
      user: CurrentUser;
    }
  | {
      status: "mfa_required" | "mfa_setup_required";
      challenge_token: string;
    };

export interface MfaSetupResponse {
  secret: string;
  provisioning_uri: string;
}
