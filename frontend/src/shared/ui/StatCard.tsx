import type { ReactNode } from "react";

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: ReactNode;
  tone?: "default" | "warning" | "danger" | "success";
}

const TONE_MAP = {
  default: "border-slate-200 bg-white",
  warning: "border-amber-200 bg-amber-50/40",
  danger: "border-red-200 bg-red-50/40",
  success: "border-emerald-200 bg-emerald-50/40",
};

export function StatCard({
  title,
  value,
  subtitle,
  icon,
  tone = "default",
}: StatCardProps) {
  return (
    <div className={`rounded-lg border p-4 shadow-xs ${TONE_MAP[tone]}`}>
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{title}</p>
        {icon && <span className="text-slate-400">{icon}</span>}
      </div>
      <p className="mt-2 text-2xl font-semibold text-slate-900">{value}</p>
      {subtitle && <p className="mt-1 text-xs text-slate-600">{subtitle}</p>}
    </div>
  );
}
