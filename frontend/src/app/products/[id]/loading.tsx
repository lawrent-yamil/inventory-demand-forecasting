import { LoadingRegion, Skeleton, StatCardsSkeleton, TableSkeleton } from "@/components/Skeleton";

function CardSkeleton({ lines = 3 }: { lines?: number }) {
  return (
    <div className="rounded-lg border border-line bg-surface p-5">
      <Skeleton className="h-5 w-36" />
      <div className="mt-4 space-y-3">
        {Array.from({ length: lines }, (_, i) => (
          <Skeleton key={i} className="h-4 w-full" />
        ))}
      </div>
    </div>
  );
}

export default function ProductLoading() {
  return (
    <LoadingRegion label="Loading product">
      <div className="space-y-6">
        <div className="space-y-2">
          <Skeleton className="h-4 w-16" />
          <Skeleton className="h-8 w-72 max-w-full" />
          <Skeleton className="h-4 w-96 max-w-full" />
        </div>
        <StatCardsSkeleton />
        <div className="rounded-lg border border-line bg-surface p-5">
          <Skeleton className="h-5 w-64 max-w-full" />
          <Skeleton className="mt-4 h-[320px] w-full" />
        </div>
        <div className="grid gap-6 lg:grid-cols-3">
          <CardSkeleton />
          <CardSkeleton />
          <CardSkeleton lines={4} />
        </div>
        <TableSkeleton rows={5} columns={4} />
      </div>
    </LoadingRegion>
  );
}
