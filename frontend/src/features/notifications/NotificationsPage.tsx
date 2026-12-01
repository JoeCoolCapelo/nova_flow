import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCheck } from "lucide-react";
import type { PaginatedResponse } from "@/features/requests/types";
import { apiRequest } from "@/shared/api/client";

export interface NotificationItem {
  id: string;
  event_type: string;
  title: string;
  body: string;
  is_read: boolean;
  created_at: string;
}

export function NotificationsPage() {
  const queryClient = useQueryClient();

  const notifQuery = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiRequest<PaginatedResponse<NotificationItem>>("/notifications/?page_size=50"),
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: ["notifications"] });

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">Centre de notifications</h1>
        <button
          type="button"
          onClick={async () => {
            await apiRequest("/notifications/read-all/", { method: "POST" });
            await refresh();
          }}
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <CheckCheck className="h-4 w-4" />
          <span>Tout marquer lu</span>
        </button>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white shadow-xs divide-y divide-slate-100">
        {(notifQuery.data?.results ?? []).length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">Aucune notification.</div>
        ) : (
          (notifQuery.data?.results ?? []).map((n) => (
            <div
              key={n.id}
              className={`flex items-start justify-between gap-4 p-4 ${
                n.is_read ? "bg-white" : "bg-brand-50/40"
              }`}
            >
              <div>
                <p className="text-sm font-semibold text-slate-900">{n.title}</p>
                <p className="mt-1 text-sm text-slate-600">{n.body}</p>
                <p className="mt-1 text-xs text-slate-400">
                  {new Date(n.created_at).toLocaleString("fr-FR")}
                </p>
              </div>
              {!n.is_read && (
                <button
                  type="button"
                  onClick={async () => {
                    await apiRequest(`/notifications/${n.id}/read/`, { method: "POST" });
                    await refresh();
                  }}
                  className="shrink-0 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  Marquer lu
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
