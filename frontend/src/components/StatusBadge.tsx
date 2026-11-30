import type { Status } from "@/lib/types";

const styles: Record<Status, string> = {
  critical: "bg-red-50 text-red-700 ring-red-600/20",
  reorder: "bg-amber-50 text-amber-800 ring-amber-600/20",
  ok: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
};

const labels: Record<Status, string> = {
  critical: "Critical",
  reorder: "Reorder",
  ok: "OK",
};

export function StatusBadge({ status }: { status: Status }) {
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${styles[status]}`}
    >
      {labels[status]}
    </span>
  );
}
