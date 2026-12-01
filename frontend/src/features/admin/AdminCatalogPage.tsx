import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ApiError } from "@/shared/api/client";
import { adminApi } from "./api";

export function AdminCatalogPage() {
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<"types" | "services" | "departments">("types");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [deptForm, setDeptForm] = useState({ code: "", name: "" });
  const [svcForm, setSvcForm] = useState({ code: "", name: "", contact_name: "", contact_email: "" });
  const [editingSchemaId, setEditingSchemaId] = useState<string | null>(null);
  const [schemaDraft, setSchemaDraft] = useState("");

  const typesQuery = useQuery({
    queryKey: ["admin", "request-types"],
    queryFn: adminApi.listAdminRequestTypes,
  });
  const servicesQuery = useQuery({
    queryKey: ["admin", "services"],
    queryFn: adminApi.listAdminServices,
  });
  const deptsQuery = useQuery({
    queryKey: ["admin", "departments"],
    queryFn: adminApi.listAdminDepartments,
  });

  const handleSaveSchema = async (id: string) => {
    setErrorMsg(null);
    try {
      const parsed = JSON.parse(schemaDraft);
      await adminApi.updateRequestType(id, { json_schema: parsed });
      await queryClient.invalidateQueries({ queryKey: ["admin", "request-types"] });
      setEditingSchemaId(null);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError
          ? err.message
          : "JSON Schema invalide : vérifiez la syntaxe JSON.",
      );
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">Catalogue & Référentiels</h1>
        <div className="inline-flex rounded-md border border-slate-200 bg-white p-1">
          {(
            [
              ["types", "Types de demandes"],
              ["services", "Services"],
              ["departments", "Départements"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setTab(key)}
              className={`rounded px-3 py-1.5 text-xs font-medium ${
                tab === key ? "bg-brand-900 text-white" : "text-slate-600"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {errorMsg && (
        <div role="alert" className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800">
          {errorMsg}
        </div>
      )}

      {tab === "types" && (
        <div className="space-y-4">
          {(typesQuery.data?.results ?? []).map((rt) => (
            <div key={rt.id} className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <span className="font-mono text-xs text-slate-500">
                    {rt.code} • v{rt.schema_version}
                  </span>
                  <h2 className="text-base font-semibold text-slate-900">{rt.name}</h2>
                  <p className="text-xs text-slate-600">
                    Service par défaut : {rt.default_service_name}
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={async () => {
                      await adminApi.updateRequestType(rt.id, { is_active: !rt.is_active });
                      await queryClient.invalidateQueries({ queryKey: ["admin", "request-types"] });
                    }}
                    className="rounded border border-slate-300 px-3 py-1 text-xs font-medium"
                  >
                    {rt.is_active ? "Désactiver" : "Activer"}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setEditingSchemaId(rt.id);
                      setSchemaDraft(JSON.stringify(rt.json_schema, null, 2));
                    }}
                    className="rounded bg-brand-900 px-3 py-1 text-xs font-medium text-white"
                  >
                    Éditer JSON Schema
                  </button>
                </div>
              </div>

              {editingSchemaId === rt.id && (
                <div className="mt-4 space-y-2 border-t border-slate-100 pt-4">
                  <textarea
                    rows={10}
                    value={schemaDraft}
                    onChange={(e) => setSchemaDraft(e.target.value)}
                    className="w-full rounded-md border border-slate-300 p-3 font-mono text-xs"
                  />
                  <div className="flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => setEditingSchemaId(null)}
                      className="rounded border border-slate-300 px-3 py-1.5 text-xs"
                    >
                      Annuler
                    </button>
                    <button
                      type="button"
                      onClick={() => handleSaveSchema(rt.id)}
                      className="rounded bg-brand-900 px-3 py-1.5 text-xs font-medium text-white"
                    >
                      Valider et sauvegarder
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === "services" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs lg:col-span-2">
            <h2 className="text-base font-semibold text-slate-900">Services de traitement</h2>
            <ul className="mt-4 divide-y divide-slate-100 text-sm">
              {(servicesQuery.data?.results ?? []).map((s) => (
                <li key={s.id} className="flex items-center justify-between py-2.5">
                  <div>
                    <p className="font-medium text-slate-900">{s.name}</p>
                    <p className="text-xs text-slate-500">
                      {s.code} {s.contact_email && `• ${s.contact_email}`}
                    </p>
                  </div>
                  <span className="text-xs text-slate-600">{s.contact_name || "-"}</span>
                </li>
              ))}
            </ul>
          </div>

          <form
            onSubmit={async (e) => {
              e.preventDefault();
              setErrorMsg(null);
              try {
                await adminApi.createService(svcForm);
                setSvcForm({ code: "", name: "", contact_name: "", contact_email: "" });
                await queryClient.invalidateQueries({ queryKey: ["admin", "services"] });
              } catch (err) {
                setErrorMsg(err instanceof ApiError ? err.message : "Erreur création service.");
              }
            }}
            className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs space-y-3"
          >
            <h3 className="text-sm font-semibold text-slate-900">Ajouter un service</h3>
            <input
              required
              placeholder="Code (ex. LEGAL)"
              value={svcForm.code}
              onChange={(e) => setSvcForm({ ...svcForm, code: e.target.value })}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Nom du service"
              value={svcForm.name}
              onChange={(e) => setSvcForm({ ...svcForm, name: e.target.value })}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              placeholder="Nom contact"
              value={svcForm.contact_name}
              onChange={(e) => setSvcForm({ ...svcForm, contact_name: e.target.value })}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="email"
              placeholder="Email contact"
              value={svcForm.contact_email}
              onChange={(e) => setSvcForm({ ...svcForm, contact_email: e.target.value })}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="w-full rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white"
            >
              Créer
            </button>
          </form>
        </div>
      )}

      {tab === "departments" && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs lg:col-span-2">
            <h2 className="text-base font-semibold text-slate-900">Départements</h2>
            <ul className="mt-4 divide-y divide-slate-100 text-sm">
              {(deptsQuery.data?.results ?? []).map((d) => (
                <li key={d.id} className="flex items-center justify-between py-2.5">
                  <span className="font-medium text-slate-900">{d.name}</span>
                  <span className="font-mono text-xs text-slate-500">{d.code}</span>
                </li>
              ))}
            </ul>
          </div>

          <form
            onSubmit={async (e) => {
              e.preventDefault();
              setErrorMsg(null);
              try {
                await adminApi.createDepartment(deptForm);
                setDeptForm({ code: "", name: "" });
                await queryClient.invalidateQueries({ queryKey: ["admin", "departments"] });
              } catch (err) {
                setErrorMsg(err instanceof ApiError ? err.message : "Erreur création département.");
              }
            }}
            className="rounded-lg border border-slate-200 bg-white p-5 shadow-xs space-y-3"
          >
            <h3 className="text-sm font-semibold text-slate-900">Ajouter un département</h3>
            <input
              required
              placeholder="Code (ex. FIN)"
              value={deptForm.code}
              onChange={(e) => setDeptForm({ ...deptForm, code: e.target.value })}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Nom du département"
              value={deptForm.name}
              onChange={(e) => setDeptForm({ ...deptForm, name: e.target.value })}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="w-full rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white"
            >
              Créer
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
