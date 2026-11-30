import {
  LoadingRegion,
  PageHeaderSkeleton,
  StatCardsSkeleton,
  TableSkeleton,
} from "@/components/Skeleton";

export default function DashboardLoading() {
  return (
    <LoadingRegion label="Loading dashboard">
      <div className="space-y-8">
        <PageHeaderSkeleton />
        <StatCardsSkeleton />
        <TableSkeleton rows={5} columns={7} />
      </div>
    </LoadingRegion>
  );
}
