import { apiRequest } from "@/shared/api/client";
import type { Role, RoleCode } from "@/features/auth/types";
import type { DepartmentItem } from "@/features/interns/types";
import type { PaginatedResponse, RequestTypeItem, ServiceTeamItem } from "@/features/requests/types";

export interface ManagedUserItem {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone: string;
  role_code: RoleCode;
  role_name: string;
  is_active: boolean;
  is_read_only: boolean;
  force_password_change: boolean;
  mfa_enabled: boolean;
  created_at: string;
}

export interface AuditLogItem {
  event_uuid: string;
  actor_id: string | null;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  old_values: Record<string, unknown> | null;
  new_values: Record<string, unknown> | null;
  ip_address: string | null;
  user_agent: string;
  previous_hash: string;
  row_hash: string;
  created_at: string;
}

export interface HolidayItem {
  id: string;
  date: string;
  label: string;
  is_recurring_annual: boolean;
}

export interface SystemSettingItem {
  key: string;
  value: unknown;
  description: string;
  updated_at: string;
}

export const adminApi = {
  listUsers: (params: Record<string, string | number | undefined>) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") query.set(k, String(v));
    });
    return apiRequest<PaginatedResponse<ManagedUserItem>>(`/admin/users/?${query.toString()}`);
  },
  listRoles: () => apiRequest<Role[]>("/admin/roles/"),
  createUser: (payload: {
    email: string;
    first_name: string;
    last_name: string;
    phone?: string;
    role_code: RoleCode;
  }) =>
    apiRequest<ManagedUserItem>("/admin/users/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateUser: (
    id: string,
    payload: { first_name?: string; last_name?: string; phone?: string; role_code?: RoleCode },
  ) =>
    apiRequest<ManagedUserItem>(`/admin/users/${id}/`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deactivateUser: (id: string) =>
    apiRequest<ManagedUserItem>(`/admin/users/${id}/deactivate/`, { method: "POST" }),

  listAuditLogs: (params: Record<string, string | number | undefined>) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") query.set(k, String(v));
    });
    return apiRequest<PaginatedResponse<AuditLogItem>>(`/audit-logs/?${query.toString()}`);
  },
  verifyAuditChain: () =>
    apiRequest<{ valid: boolean; checked_count: number; broken_entry_id: number | null }>(
      "/audit-logs/verify-chain/",
    ),

  listAdminDepartments: () =>
    apiRequest<PaginatedResponse<DepartmentItem>>("/admin/departments/?page_size=100"),
  createDepartment: (payload: { code: string; name: string }) =>
    apiRequest<DepartmentItem>("/admin/departments/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listAdminServices: () =>
    apiRequest<PaginatedResponse<ServiceTeamItem>>("/admin/services/?page_size=100"),
  createService: (payload: {
    code: string;
    name: string;
    contact_name?: string;
    contact_email?: string;
  }) =>
    apiRequest<ServiceTeamItem>("/admin/services/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listAdminRequestTypes: () =>
    apiRequest<PaginatedResponse<RequestTypeItem>>("/admin/request-types/?page_size=100"),
  updateRequestType: (id: string, payload: { is_active?: boolean; json_schema?: unknown }) =>
    apiRequest<RequestTypeItem>(`/admin/request-types/${id}/`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  listHolidays: () => apiRequest<PaginatedResponse<HolidayItem>>("/admin/holidays/?page_size=100"),
  createHoliday: (payload: { date: string; label: string; is_recurring_annual: boolean }) =>
    apiRequest<HolidayItem>("/admin/holidays/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteHoliday: (id: string) =>
    apiRequest<void>(`/admin/holidays/${id}/`, { method: "DELETE" }),

  listSettings: () => apiRequest<SystemSettingItem[]>("/admin/settings/"),
  upsertSetting: (payload: { key: string; value: unknown; description?: string }) =>
    apiRequest<SystemSettingItem>("/admin/settings/", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
};
