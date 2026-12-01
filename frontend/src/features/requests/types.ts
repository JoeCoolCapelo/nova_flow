import type { JsonSchemaObject } from "@/shared/ui/DynamicJsonSchemaForm";

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface RequestTypeItem {
  id: string;
  code: string;
  family: "CURSUS" | "MATERIAL_ENV" | "INCIDENT" | "INTERNSHIP_LIFE";
  name: string;
  description: string;
  default_service: string;
  default_service_name: string;
  is_incident: boolean;
  requires_asset_return: boolean;
  tracks_payment: boolean;
  tracks_access_expiration: boolean;
  requires_post_approval_closure: boolean;
  json_schema: JsonSchemaObject;
  schema_version: number;
  is_active: boolean;
}

export interface RequestItem {
  id: string;
  reference_number: string;
  requester_id: string;
  requester_name: string;
  requester_role: string;
  intern_profile_id: string | null;
  department_id: string | null;
  department_name: string | null;
  request_type_id: string;
  request_type_code: string;
  request_type_name: string;
  is_incident: boolean;
  schema_version: number;
  title: string;
  description: string;
  priority: "NORMAL" | "HIGH" | "URGENT";
  priority_label: string;
  priority_override_reason: string;
  status: string;
  status_label: string;
  assigned_handler_id: string | null;
  assigned_handler_name: string | null;
  data: Record<string, unknown>;
  is_blocking: boolean;
  location: string;
  payment_status: "NOT_APPLICABLE" | "TO_PAY" | "PAID";
  paid_at: string | null;
  requires_asset_return: boolean;
  asset_returned_at: string | null;
  access_expires_at: string | null;
  decision_at: string | null;
  closed_at: string | null;
  cancelled_reason: string;
  submitted_at: string | null;
  info_requested_at: string | null;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface RequestComment {
  id: string;
  author_id: string;
  author_name: string;
  author_role: string;
  body: string;
  is_internal: boolean;
  created_at: string;
}

export interface RequestHistoryEntry {
  id: string;
  from_status: string;
  to_status: string;
  actor_id: string;
  actor_name: string;
  actor_role: string;
  is_admin_override: boolean;
  comment_or_reason: string;
  payload_diff: Record<string, unknown> | null;
  created_at: string;
}

export interface RequestAttachment {
  id: string;
  request_id: string;
  uploaded_by_name: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  scan_status: string;
  exif_stripped: boolean;
  context: string;
  created_at: string;
}

export interface ServiceTeamItem {
  id: string;
  code: string;
  name: string;
  contact_name: string;
  contact_email: string;
  contact_phone: string;
  is_active: boolean;
}

export interface InternDashboardData {
  profile: {
    id: string;
    department: string;
    start_date: string;
    planned_end_date: string;
    status: string;
    is_read_only: boolean;
  } | null;
  counts: {
    drafts: number;
    in_progress: number;
    info_requested: number;
    incidents_to_confirm: number;
  };
  action_required: Array<{
    id: string;
    reference_number: string;
    title: string;
    status: string;
    request_type__name: string;
    updated_at: string;
  }>;
  recent_requests: Array<{
    id: string;
    reference_number: string;
    title: string;
    status: string;
    priority: string;
    request_type__name: string;
    created_at: string;
  }>;
}
