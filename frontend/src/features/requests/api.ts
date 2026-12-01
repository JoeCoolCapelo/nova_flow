import { apiRequest } from "@/shared/api/client";
import type {
  InternDashboardData,
  PaginatedResponse,
  RequestAttachment,
  RequestComment,
  RequestHistoryEntry,
  RequestItem,
  RequestTypeItem,
  ServiceTeamItem,
} from "./types";

export const requestsApi = {
  getInternDashboard: () => apiRequest<InternDashboardData>("/reporting/dashboard/"),

  listRequestTypes: () => apiRequest<RequestTypeItem[]>("/request-types/"),

  listServices: () => apiRequest<ServiceTeamItem[]>("/services/"),

  listRequests: (params: Record<string, string | number | undefined>) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") query.set(k, String(v));
    });
    return apiRequest<PaginatedResponse<RequestItem>>(`/requests/?${query.toString()}`);
  },

  getRequest: (id: string) => apiRequest<RequestItem>(`/requests/${id}/`),

  checkDuplicates: (payload: {
    request_type_id: string;
    title: string;
    data: Record<string, unknown>;
  }) =>
    apiRequest<{
      duplicates: Array<{ id: string; reference_number: string; title: string; status: string }>;
    }>("/requests/check-duplicates/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createRequest: (payload: {
    request_type_id: string;
    title: string;
    description: string;
    priority: string;
    data: Record<string, unknown>;
  }) =>
    apiRequest<RequestItem>("/requests/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateRequest: (
    id: string,
    payload: {
      title?: string;
      description?: string;
      priority?: string;
      data?: Record<string, unknown>;
    },
  ) =>
    apiRequest<RequestItem>(`/requests/${id}/`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteDraft: (id: string) =>
    apiRequest<void>(`/requests/${id}/`, { method: "DELETE" }),

  submitRequest: (id: string) =>
    apiRequest<RequestItem>(`/requests/${id}/submit/`, { method: "POST" }),

  takeCharge: (id: string) =>
    apiRequest<RequestItem>(`/requests/${id}/take-charge/`, { method: "POST" }),

  transitionRequest: (
    id: string,
    payload: { to_status: string; comment?: string; reason?: string },
  ) =>
    apiRequest<RequestItem>(`/requests/${id}/transition/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  adminOverride: (
    id: string,
    payload: { to_status: string; reason: string; comment?: string },
  ) =>
    apiRequest<RequestItem>(`/requests/${id}/override/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  transmitIncident: (
    id: string,
    payload: {
      service_team_id: string;
      contact_name: string;
      contact_email?: string;
      comment?: string;
    },
  ) =>
    apiRequest<{ request: RequestItem }>(`/requests/${id}/transmit/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updatePaymentStatus: (id: string, payment_status: "TO_PAY" | "PAID") =>
    apiRequest<RequestItem>(`/requests/${id}/payment/`, {
      method: "PATCH",
      body: JSON.stringify({ payment_status }),
    }),

  markAssetReturned: (id: string) =>
    apiRequest<RequestItem>(`/requests/${id}/asset-return/`, {
      method: "PATCH",
      body: JSON.stringify({}),
    }),

  listComments: (id: string) => apiRequest<RequestComment[]>(`/requests/${id}/comments/`),

  addComment: (id: string, payload: { body: string; is_internal?: boolean }) =>
    apiRequest<RequestComment>(`/requests/${id}/comments/`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listHistory: (id: string) => apiRequest<RequestHistoryEntry[]>(`/requests/${id}/history/`),

  listAttachments: (id: string) =>
    apiRequest<RequestAttachment[]>(`/requests/${id}/attachments/`),

  uploadAttachment: (id: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest<RequestAttachment>(`/requests/${id}/attachments/`, {
      method: "POST",
      body: formData,
    });
  },

  getAttachmentDownloadUrl: (attachmentId: string) =>
    apiRequest<{ download_url: string; expires_in_seconds: number }>(
      `/attachments/${attachmentId}/download/`,
    ),
};
