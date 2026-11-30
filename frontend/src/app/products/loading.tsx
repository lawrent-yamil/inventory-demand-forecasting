import { LoadingRegion, Skeleton, TableSkeleton } from "@/components/Skeleton";

export default function ProductsLoading() {
  return (
    <LoadingRegion label="Loading products">
      <div className="space-y-6">
        <div className="space-y-2">
          <Skeleton className="h-7 w-36" />
          <Skeleton className="h-4 w-24" />
        </div>
        <div className="flex flex-wrap gap-3">
          <Skeleton className="h-10 w-64" />
          <Skeleton className="h-10 w-40" />
          <Skeleton className="h-10 w-20" />
        </div>
        <TableSkeleton rows={10} columns={7} />
      </div>
    </LoadingRegion>
  );
}
