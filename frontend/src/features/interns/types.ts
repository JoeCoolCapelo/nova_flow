export interface DepartmentItem {
  id: string;
  code: string;
  name: string;
  is_active: boolean;
}

export interface InternProfileItem {
  id: string;
  user_id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone: string;
  is_active: boolean;
  is_read_only: boolean;
  department_id: string;
  department_name: string;
  school: string;
  field_of_study: string;
  tutor_name: string;
  start_date: string;
  planned_end_date: string;
  actual_end_date: string | null;
  convention_end_date: string | null;
  status: "UPCOMING" | "ACTIVE" | "COMPLETED";
  status_label: string;
  status_change_reason: string;
  certificate_issued_at: string | null;
  created_at: string;
}

export interface ChecklistItem {
  id: string;
  checklist_type: "ARRIVAL" | "EXIT";
  label: string;
  is_required: boolean;
  is_completed: boolean;
  completed_at: string | null;
  completed_by_name: string | null;
  generates_task: boolean;
  sort_order: number;
}

export interface ManagementDashboardData {
  intern_counts: {
    upcoming: number;
    active: number;
    completed: number;
    ending_soon: number;
  };
  request_counts: {
    submitted: number;
    in_progress: number;
    blocking_incidents: number;
    unpaid_approved: number;
  };
  open_tasks_count: number;
  urgent_queue: Array<{
    id: string;
    reference_number: string;
    title: string;
    status: string;
    priority: string;
    is_blocking: boolean;
    submitted_at: string;
    requester__first_name: string;
    requester__last_name: string;
    request_type__name: string;
  }>;
  ending_interns: Array<{
    id: string;
    user__first_name: string;
    user__last_name: string;
    department__name: string;
    planned_end_date: string;
  }>;
}
