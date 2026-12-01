interface JsonSchemaProperty {
  type?: string;
  format?: string;
  enum?: string[];
  minLength?: number;
  maxLength?: number;
  minimum?: number;
  maximum?: number;
  exclusiveMinimum?: number;
}

export interface JsonSchemaObject {
  type: "object";
  required?: string[];
  properties: Record<string, JsonSchemaProperty>;
}

const FIELD_LABELS: Record<string, string> = {
  tool_name: "Outil ou logiciel demandé",
  access_type: "Type d'accès",
  intended_use: "Usage prévu",
  desired_date: "Date souhaitée",
  access_expires_at: "Date d'expiration souhaitée",
  subject: "Sujet",
  need_type: "Type de besoin",
  availability: "Disponibilités",
  reason: "Motif",
  document_type: "Type de document",
  change_nature: "Nature du changement",
  equipment_type: "Type d'équipement",
  quantity: "Quantité",
  loan_duration_days: "Durée du prêt (jours)",
  item: "Objet / fourniture",
  estimated_amount: "Coût estimé",
  currency: "Devise",
  justification: "Justification",
  resource_type: "Ressource demandée",
  start_date: "Date de début",
  end_date: "Date de fin",
  category: "Catégorie",
  location: "Lieu exact",
  is_blocking: "Incident bloquant (interrompt mon travail)",
  destination: "Destination",
  transport: "Moyen de transport",
  estimated_budget: "Budget estimé",
  amount: "Montant",
  expense_date: "Date de la dépense",
};

interface DynamicJsonSchemaFormProps {
  schema: JsonSchemaObject;
  values: Record<string, unknown>;
  onChange: (nextValues: Record<string, unknown>) => void;
  disabled?: boolean;
}

export function DynamicJsonSchemaForm({
  schema,
  values,
  onChange,
  disabled = false,
}: DynamicJsonSchemaFormProps) {
  const requiredSet = new Set(schema.required ?? []);

  const updateField = (key: string, val: unknown) => {
    onChange({ ...values, [key]: val });
  };

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      {Object.entries(schema.properties).map(([key, prop]) => {
        if (key === "duration_business_days") return null; // Calculé côté serveur (RG-30)

        const label = FIELD_LABELS[key] ?? key;
        const isRequired = requiredSet.has(key);
        const currentVal = values[key];

        if (prop.type === "boolean") {
          return (
            <label
              key={key}
              className="sm:col-span-2 flex items-center gap-2.5 rounded-md border border-slate-200 bg-slate-50 px-3 py-2.5 text-sm text-slate-800"
            >
              <input
                type="checkbox"
                disabled={disabled}
                checked={Boolean(currentVal)}
                onChange={(e) => updateField(key, e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-brand-900 focus:ring-brand-600"
              />
              <span>{label}</span>
            </label>
          );
        }

        if (prop.enum && prop.enum.length > 0) {
          return (
            <div key={key}>
              <label className="block text-sm font-medium text-slate-700">
                {label} {isRequired && <span className="text-red-600">*</span>}
              </label>
              <select
                disabled={disabled}
                required={isRequired}
                value={typeof currentVal === "string" ? currentVal : ""}
                onChange={(e) => updateField(key, e.target.value)}
                className="mt-1 block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20"
              >
                <option value="">Sélectionner...</option>
                {prop.enum.map((opt) => (
                  <option key={opt} value={opt}>
                    {opt.replaceAll("_", " ")}
                  </option>
                ))}
              </select>
            </div>
          );
        }

        const inputType =
          prop.format === "date"
            ? "date"
            : prop.type === "integer" || prop.type === "number"
              ? "number"
              : "text";

        return (
          <div key={key} className={key === "reason" || key === "justification" ? "sm:col-span-2" : ""}>
            <label className="block text-sm font-medium text-slate-700">
              {label} {isRequired && <span className="text-red-600">*</span>}
            </label>
            <input
              type={inputType}
              disabled={disabled}
              required={isRequired}
              step={prop.type === "number" ? "any" : undefined}
              value={
                currentVal === undefined || currentVal === null ? "" : String(currentVal)
              }
              onChange={(e) => {
                const raw = e.target.value;
                if (raw === "") {
                  const clone = { ...values };
                  delete clone[key];
                  onChange(clone);
                  return;
                }
                if (prop.type === "integer") {
                  updateField(key, Number.parseInt(raw, 10));
                } else if (prop.type === "number") {
                  updateField(key, Number.parseFloat(raw));
                } else {
                  updateField(key, raw);
                }
              }}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20"
            />
          </div>
        );
      })}
    </div>
  );
}
