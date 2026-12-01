import { useState } from "react";
import { Link, useNavigate } from "react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Upload } from "lucide-react";
import { ApiError } from "@/shared/api/client";
import { DynamicJsonSchemaForm } from "@/shared/ui/DynamicJsonSchemaForm";
import { requestsApi } from "./api";
import type { RequestTypeItem } from "./types";

const FAMILY_LABELS: Record<RequestTypeItem["family"], string> = {
  CURSUS: "Cursus et encadrement",
  MATERIAL_ENV: "Matériel et environnement",
  INCIDENT: "Incidents et pannes",
  INTERNSHIP_LIFE: "Vie du stage",
};

export function NewRequestPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: requestTypes = [], isLoading } = useQuery({
    queryKey: ["request-types"],
    queryFn: requestsApi.listRequestTypes,
  });

  const [selectedFamily, setSelectedFamily] = useState<string>("CURSUS");
  const [selectedTypeId, setSelectedTypeId] = useState<string>("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<"NORMAL" | "HIGH" | "URGENT">("NORMAL");
  const [dynamicData, setDynamicData] = useState<Record<string, unknown>>({});
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [duplicates, setDuplicates] = useState<
    Array<{ id: string; reference_number: string; title: string; status: string }>
  >([]);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const filteredTypes = requestTypes.filter((rt) => rt.family === selectedFamily);
  const selectedType =
    requestTypes.find((rt) => rt.id === selectedTypeId) ?? filteredTypes[0] ?? null;

  const handleFamilyChange = (family: string) => {
    setSelectedFamily(family);
    const first = requestTypes.find((rt) => rt.family === family);
    setSelectedTypeId(first?.id ?? "");
    setDynamicData({});
    setDuplicates([]);
  };

  const handleTypeChange = (typeId: string) => {
    setSelectedTypeId(typeId);
    setDynamicData({});
    setDuplicates([]);
  };

  const handleDuplicateCheck = async () => {
    if (!selectedType || !title.trim()) return;
    try {
      const res = await requestsApi.checkDuplicates({
        request_type_id: selectedType.id,
        title,
        data: dynamicData,
      });
      setDuplicates(res.duplicates);
    } catch {
      // Vérification informative non bloquante (RG-19)
    }
  };

  const handleSave = async (submitImmediately: boolean) => {
    if (!selectedType) return;
    setErrorMessage(null);
    setIsSubmitting(true);
    try {
      const created = await requestsApi.createRequest({
        request_type_id: selectedType.id,
        title,
        description,
        priority,
        data: dynamicData,
      });

      if (selectedFile) {
        await requestsApi.uploadAttachment(created.id, selectedFile);
      }

      if (submitImmediately) {
        await requestsApi.submitRequest(created.id);
      }

      await queryClient.invalidateQueries({ queryKey: ["requests"] });
      await queryClient.invalidateQueries({ queryKey: ["reporting"] });
      navigate(`/requests/${created.id}`);
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMessage(err.message);
      } else {
        setErrorMessage("Impossible d'enregistrer la demande.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return <div className="text-sm text-slate-600">Chargement du catalogue...</div>;
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-slate-900">Nouvelle demande</h1>
        <Link to="/requests/mine" className="text-sm text-slate-600 hover:underline">
          Retour à mes demandes
        </Link>
      </div>

      {errorMessage && (
        <div
          role="alert"
          className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-800"
        >
          {errorMessage}
        </div>
      )}

      {duplicates.length > 0 && (
        <div className="rounded-md border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
          <div className="flex items-center gap-2 font-semibold">
            <AlertTriangle className="h-4 w-4" />
            <span>Avertissement doublon détecté (RG-19)</span>
          </div>
          <p className="mt-1">Une demande active similaire existe déjà :</p>
          <ul className="mt-1 list-disc pl-5">
            {duplicates.map((d) => (
              <li key={d.id}>
                <span className="font-mono text-xs">{d.reference_number}</span> — {d.title}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="space-y-6 rounded-lg border border-slate-200 bg-white p-6 shadow-xs">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-slate-700">Famille</label>
            <select
              value={selectedFamily}
              onChange={(e) => handleFamilyChange(e.target.value)}
              className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              {Object.entries(FAMILY_LABELS).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Type de demande</label>
            <select
              value={selectedType?.id ?? ""}
              onChange={(e) => handleTypeChange(e.target.value)}
              className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              {filteredTypes.map((rt) => (
                <option key={rt.id} value={rt.id}>
                  {rt.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700">
              Objet / Titre <span className="text-red-600">*</span>
            </label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              onBlur={handleDuplicateCheck}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">Priorité</label>
            <select
              value={
                selectedType?.is_incident && dynamicData.is_blocking && priority === "NORMAL"
                  ? "HIGH"
                  : priority
              }
              onChange={(e) => setPriority(e.target.value as "NORMAL" | "HIGH" | "URGENT")}
              className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="NORMAL">Normale</option>
              <option value="HIGH">Haute</option>
              <option value="URGENT">Urgente</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700">
            Description détaillée <span className="text-red-600">*</span>
          </label>
          <textarea
            rows={3}
            required
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
        </div>

        {selectedType && (
          <div className="border-t border-slate-200 pt-5">
            <h2 className="mb-3 text-sm font-semibold text-slate-900">
              Champs spécifiques — {selectedType.name}
            </h2>
            <DynamicJsonSchemaForm
              schema={selectedType.json_schema}
              values={dynamicData}
              onChange={setDynamicData}
            />
          </div>
        )}

        <div className="border-t border-slate-200 pt-5">
          <label className="block text-sm font-medium text-slate-700">
            Pièce jointe (max 5 Mo —{" "}
            {selectedType?.is_incident ? "JPG ou PNG uniquement" : "PDF, JPG ou PNG"})
          </label>
          <label className="mt-2 flex cursor-pointer items-center gap-3 rounded-md border border-dashed border-slate-300 bg-slate-50 px-4 py-3 text-sm text-slate-600 hover:bg-slate-100">
            <Upload className="h-4 w-4" />
            <span>
              {selectedFile
                ? `${selectedFile.name} (${(selectedFile.size / 1024).toFixed(0)} Ko)`
                : "Choisir un fichier..."}
            </span>
            <input
              type="file"
              className="hidden"
              accept={selectedType?.is_incident ? "image/jpeg,image/png" : ".pdf,.jpg,.jpeg,.png"}
              onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
            />
          </label>
        </div>

        <div className="flex flex-col gap-3 border-t border-slate-200 pt-5 sm:flex-row sm:justify-end">
          <button
            type="button"
            disabled={isSubmitting}
            onClick={() => handleSave(false)}
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            Enregistrer en brouillon
          </button>
          <button
            type="button"
            disabled={isSubmitting}
            onClick={() => handleSave(true)}
            className="rounded-md bg-brand-900 px-4 py-2 text-sm font-medium text-white hover:bg-brand-800 disabled:opacity-60"
          >
            {isSubmitting ? "Envoi..." : "Soumettre la demande"}
          </button>
        </div>
      </div>
    </div>
  );
}
