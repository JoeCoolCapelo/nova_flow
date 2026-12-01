import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { adminApi } from "./api";

export function AdminSettingsPage() {
  const queryClient = useQueryClient();
  const [holidayForm, setHolidayForm] = useState({
    date: "",
    label: "",
    is_recurring_annual: false,
  });
  const [settingKey, setSettingKey] = useState("intern_read_only_retention_days");
  const [settingVal, setSettingVal] = useState("30");

  const holidaysQuery = useQuery({
    queryKey: ["admin", "holidays"],
    queryFn: adminApi.listHolidays,
  });
  const settingsQuery = useQuery({
    queryKey: ["admin", "settings"],
    queryFn: adminApi.listSettings,
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Paramètres & Jours fériés</h1>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <h2 className="text-base font-semibold text-slate-900">Calendrier des jours fériés</h2>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await adminApi.createHoliday(holidayForm);
              setHolidayForm({ date: "", label: "", is_recurring_annual: false });
              await queryClient.invalidateQueries({ queryKey: ["admin", "holidays"] });
            }}
            className="grid grid-cols-1 gap-3 sm:grid-cols-3"
          >
            <input
              type="date"
              required
              value={holidayForm.date}
              onChange={(e) => setHolidayForm({ ...holidayForm, date: e.target.value })}
              className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Libellé (ex. Noël)"
              value={holidayForm.label}
              onChange={(e) => setHolidayForm({ ...holidayForm, label: e.target.value })}
              className="rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="rounded-md bg-brand-900 px-3 py-2 text-sm font-medium text-white"
            >
              Ajouter
            </button>
          </form>

          <ul className="divide-y divide-slate-100 text-sm">
            {(holidaysQuery.data?.results ?? []).map((h) => (
              <li key={h.id} className="flex items-center justify-between py-2">
                <div>
                  <span className="font-mono text-xs text-slate-600">{h.date}</span>{" "}
                  <span className="font-medium text-slate-900">{h.label}</span>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    await adminApi.deleteHoliday(h.id);
                    await queryClient.invalidateQueries({ queryKey: ["admin", "holidays"] });
                  }}
                  className="text-red-600 hover:text-red-800"
                  aria-label="Supprimer"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <h2 className="text-base font-semibold text-slate-900">Paramètres système</h2>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              let parsed: unknown = settingVal;
              try {
                parsed = JSON.parse(settingVal);
              } catch {
                parsed = settingVal;
              }
              await adminApi.upsertSetting({ key: settingKey, value: parsed });
              await queryClient.invalidateQueries({ queryKey: ["admin", "settings"] });
            }}
            className="space-y-3"
          >
            <input
              required
              value={settingKey}
              onChange={(e) => setSettingKey(e.target.value)}
              placeholder="Clé du paramètre"
              className="w-full rounded-md border border-slate-300 px-3 py-2 font-mono text-xs"
            />
            <input
              required
              value={settingVal}
              onChange={(e) => setSettingVal(e.target.value)}
              placeholder="Valeur JSON (ex. 30)"
              className="w-full rounded-md border border-slate-300 px-3 py-2 font-mono text-xs"
            />
            <button
              type="submit"
              className="rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white"
            >
              Enregistrer paramètre
            </button>
          </form>

          <ul className="divide-y divide-slate-100 text-xs">
            {(settingsQuery.data ?? []).map((s) => (
              <li key={s.key} className="flex items-center justify-between py-2">
                <span className="font-mono font-semibold text-slate-800">{s.key}</span>
                <span className="font-mono text-slate-600">{JSON.stringify(s.value)}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
