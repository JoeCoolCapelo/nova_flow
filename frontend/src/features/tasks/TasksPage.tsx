import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { useAuth } from "@/features/auth/AuthContext";
import type { PaginatedResponse } from "@/features/requests/types";
import { apiRequest } from "@/shared/api/client";
import { PriorityBadge } from "@/shared/ui/StatusBadge";

interface TaskItem {
  id: string;
  title: string;
  description: string;
  due_date: string | null;
  priority: "NORMAL" | "HIGH" | "URGENT";
  status: "TODO" | "IN_PROGRESS" | "DONE" | "BLOCKED";
}

export function TasksPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const isReadOnlyAdmin = user?.role.code === "ADMIN";

  const [title, setTitle] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [priority, setPriority] = useState<"NORMAL" | "HIGH" | "URGENT">("NORMAL");

  const tasksQuery = useQuery({
    queryKey: ["tasks"],
    queryFn: () => apiRequest<PaginatedResponse<TaskItem>>("/tasks/?page_size=100"),
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: ["tasks"] });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">Tâches Office Manager</h1>
        {isReadOnlyAdmin && (
          <span className="rounded bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
            Consultation seule (Admin)
          </span>
        )}
      </div>

      {!isReadOnlyAdmin && (
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            await apiRequest("/tasks/", {
              method: "POST",
              body: JSON.stringify({ title, due_date: dueDate || null, priority }),
            });
            setTitle("");
            setDueDate("");
            await refresh();
          }}
          className="grid grid-cols-1 gap-3 rounded-lg border border-slate-200 bg-white p-4 shadow-xs sm:grid-cols-4"
        >
          <input
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Nouvelle tâche..."
            className="sm:col-span-2 rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="date"
            value={dueDate}
            onChange={(e) => setDueDate(e.target.value)}
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex gap-2">
            <select
              value={priority}
              onChange={(e) => setPriority(e.target.value as "NORMAL" | "HIGH" | "URGENT")}
              className="flex-1 rounded-md border border-slate-300 bg-white px-2 py-2 text-sm"
            >
              <option value="NORMAL">Normale</option>
              <option value="HIGH">Haute</option>
              <option value="URGENT">Urgente</option>
            </select>
            <button
              type="submit"
              className="inline-flex items-center gap-1 rounded-md bg-brand-900 px-3 py-2 text-sm font-medium text-white"
            >
              <Plus className="h-4 w-4" />
            </button>
          </div>
        </form>
      )}

      <div className="rounded-lg border border-slate-200 bg-white shadow-xs divide-y divide-slate-100">
        {(tasksQuery.data?.results ?? []).length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">Aucune tâche en cours.</div>
        ) : (
          (tasksQuery.data?.results ?? []).map((task) => (
            <div key={task.id} className="flex items-center justify-between gap-4 p-4 text-sm">
              <div>
                <p className="font-medium text-slate-900">{task.title}</p>
                <p className="text-xs text-slate-500">
                  {task.due_date ? `Échéance : ${task.due_date}` : "Sans échéance"}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <PriorityBadge priority={task.priority} />
                <select
                  disabled={isReadOnlyAdmin}
                  value={task.status}
                  onChange={async (e) => {
                    await apiRequest(`/tasks/${task.id}/`, {
                      method: "PATCH",
                      body: JSON.stringify({ status: e.target.value }),
                    });
                    await refresh();
                  }}
                  className="rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                >
                  <option value="TODO">À faire</option>
                  <option value="IN_PROGRESS">En cours</option>
                  <option value="DONE">Terminée</option>
                  <option value="BLOCKED">Bloquée</option>
                </select>
                {!isReadOnlyAdmin && (
                  <button
                    type="button"
                    onClick={async () => {
                      await apiRequest(`/tasks/${task.id}/`, { method: "DELETE" });
                      await refresh();
                    }}
                    className="text-slate-400 hover:text-red-700"
                    aria-label="Supprimer"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
