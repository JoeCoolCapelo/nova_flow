import type { ReactNode } from "react";
import {
  AlertTriangle,
  Archive,
  ArrowUp,
  Ban,
  CheckCircle2,
  Clock,
  HelpCircle,
  Minus,
  Pencil,
  Send,
  Share2,
  XCircle,
} from "lucide-react";

const STATUS_CONFIG: Record<
  string,
  { label: string; classes: string; icon: ReactNode }
> = {
  DRAFT: {
    label: "Brouillon",
    classes: "bg-slate-100 text-slate-700 border-slate-300",
    icon: <Pencil className="h-3 w-3" />,
  },
  SUBMITTED: {
    label: "Soumise",
    classes: "bg-blue-50 text-blue-700 border-blue-200",
    icon: <Send className="h-3 w-3" />,
  },
  IN_PROGRESS: {
    label: "En cours",
    classes: "bg-amber-50 text-amber-800 border-amber-200",
    icon: <Clock className="h-3 w-3" />,
  },
  INFO_REQUESTED: {
    label: "Info demandée",
    classes: "bg-orange-50 text-orange-800 border-orange-200",
    icon: <HelpCircle className="h-3 w-3" />,
  },
  TRANSMITTED: {
    label: "Transmise",
    classes: "bg-purple-50 text-purple-800 border-purple-200",
    icon: <Share2 className="h-3 w-3" />,
  },
  RESOLVED: {
    label: "Résolue",
    classes: "bg-cyan-50 text-cyan-800 border-cyan-200",
    icon: <CheckCircle2 className="h-3 w-3" />,
  },
  APPROVED: {
    label: "Approuvée",
    classes: "bg-emerald-50 text-emerald-800 border-emerald-200",
    icon: <CheckCircle2 className="h-3 w-3" />,
  },
  REJECTED: {
    label: "Rejetée",
    classes: "bg-red-50 text-red-800 border-red-200",
    icon: <XCircle className="h-3 w-3" />,
  },
  CANCELLED: {
    label: "Annulée",
    classes: "bg-slate-100 text-slate-600 border-slate-200",
    icon: <Ban className="h-3 w-3" />,
  },
  CLOSED: {
    label: "Clôturée",
    classes: "bg-slate-200 text-slate-800 border-slate-300",
    icon: <Archive className="h-3 w-3" />,
  },
  UPCOMING: {
    label: "À venir",
    classes: "bg-blue-50 text-blue-700 border-blue-200",
    icon: <Clock className="h-3 w-3" />,
  },
  ACTIVE: {
    label: "En cours",
    classes: "bg-emerald-50 text-emerald-800 border-emerald-200",
    icon: <CheckCircle2 className="h-3 w-3" />,
  },
  COMPLETED: {
    label: "Terminé",
    classes: "bg-slate-200 text-slate-800 border-slate-300",
    icon: <Archive className="h-3 w-3" />,
  },
};

const PRIORITY_CONFIG: Record<
  string,
  { label: string; classes: string; icon: ReactNode }
> = {
  NORMAL: {
    label: "Normale",
    classes: "bg-slate-100 text-slate-700 border-slate-200",
    icon: <Minus className="h-3 w-3" />,
  },
  HIGH: {
    label: "Haute",
    classes: "bg-orange-50 text-orange-800 border-orange-200",
    icon: <ArrowUp className="h-3 w-3" />,
  },
  URGENT: {
    label: "Urgente",
    classes: "bg-red-50 text-red-800 border-red-200",
    icon: <AlertTriangle className="h-3 w-3" />,
  },
};

export function StatusBadge({ status }: { status: string }) {
  const cfg = STATUS_CONFIG[status] ?? {
    label: status,
    classes: "bg-slate-100 text-slate-700 border-slate-200",
    icon: null,
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cfg.classes}`}
    >
      {cfg.icon}
      <span>{cfg.label}</span>
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: string }) {
  const cfg = PRIORITY_CONFIG[priority] ?? PRIORITY_CONFIG.NORMAL;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${cfg.classes}`}
    >
      {cfg.icon}
      <span>{cfg.label}</span>
    </span>
  );
}
