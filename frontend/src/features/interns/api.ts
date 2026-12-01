import { apiRequest } from "@/shared/api/client";
import type { PaginatedResponse } from "@/features/requests/types";
import type {
  ChecklistItem,
  DepartmentItem,
  InternProfileItem,
  ManagementDashboardData,
} from "./types";

export const internsApi = {
  getManagementDashboard: () => apiRequest<ManagementDashboardData>("/reporting/dashboard/"),

  listDepartments: () => apiRequest<DepartmentItem[]>("/departments/"),

  getMyProfile: () => apiRequest<InternProfileItem>("/interns/me/"),

  listInterns: (params: Record<string, string | number | undefined>) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") query.set(k, String(v));
    });
    return apiRequest<PaginatedResponse<InternProfileItem>>(`/interns/?${query.toString()}`);
  },

  getIntern: (id: string) => apiRequest<InternProfileItem>(`/interns/${id}/`),

  createIntern: (payload: {
    email: string;
    first_name: string;
    last_name: string;
    phone?: string;
    department_id: string;
    school: string;
    field_of_study: string;
    tutor_name: string;
    start_date: string;
    planned_end_date: string;
    convention_end_date?: string | null;
  }) =>
    apiRequest<InternProfileItem>("/interns/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  extendOrTerminate: (
    id: string,
    payload: { planned_end_date?: string | null; actual_end_date?: string | null; reason: string },
  ) =>
    apiRequest<InternProfileItem>(`/interns/${id}/extend-or-terminate/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listChecklist: (internId: string) =>
    apiRequest<ChecklistItem[]>(`/interns/${internId}/checklist/`),

  toggleChecklistItem: (internId: string, itemId: string, is_completed: boolean) =>
    apiRequest<ChecklistItem>(`/interns/${internId}/checklist/${itemId}/toggle/`, {
      method: "POST",
      body: JSON.stringify({ is_completed }),
    }),

  completeInternship: (internId: string, admin_override_reason = "") =>
    apiRequest<InternProfileItem>(`/interns/${internId}/complete/`, {
      method: "POST",
      body: JSON.stringify({ admin_override_reason }),
    }),

  issueCertificate: (internId: string) =>
    apiRequest<InternProfileItem>(`/interns/${internId}/issue-certificate/`, {
      method: "POST",
      body: JSON.stringify({}),
    }),
};
