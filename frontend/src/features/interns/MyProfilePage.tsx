import { useQuery } from "@tanstack/react-query";
import { internsApi } from "./api";
import { StatusBadge } from "@/shared/ui/StatusBadge";

export function MyProfilePage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["interns", "me"],
    queryFn: internsApi.getMyProfile,
  });

  if (isLoading) return <div className="text-sm text-slate-600">Chargement de votre fiche...</div>;
  if (isError || !data) {
    return (
      <div className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-800">
        Impossible de charger votre fiche stagiaire.
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">
            {data.first_name} {data.last_name}
          </h1>
          <p className="text-sm text-slate-600">{data.email}</p>
        </div>
        <StatusBadge status={data.status} />
      </div>

      <div className="grid grid-cols-1 gap-4 rounded-lg border border-slate-200 bg-white p-6 shadow-xs sm:grid-cols-2">
        <div>
          <p className="text-xs uppercase text-slate-500">Département</p>
          <p className="mt-1 text-sm font-medium text-slate-900">{data.department_name}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-500">Tuteur</p>
          <p className="mt-1 text-sm font-medium text-slate-900">{data.tutor_name}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-500">École / Université</p>
          <p className="mt-1 text-sm font-medium text-slate-900">{data.school}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-500">Filière</p>
          <p className="mt-1 text-sm font-medium text-slate-900">{data.field_of_study}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-500">Date de début</p>
          <p className="mt-1 text-sm font-medium text-slate-900">{data.start_date}</p>
        </div>
        <div>
          <p className="text-xs uppercase text-slate-500">Date de fin prévue</p>
          <p className="mt-1 text-sm font-medium text-slate-900">{data.planned_end_date}</p>
        </div>
      </div>
    </div>
  );
}
