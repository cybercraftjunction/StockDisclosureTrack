import { Card } from "@/components/ui/card";
import { PageHeaderSkeleton, PeopleGridSkeleton, Skeleton } from "@/components/ui/skeleton";

export default function PeopleLoading() {
  return (
    <div className="dt-page" aria-busy aria-label="Loading individuals">
      <PageHeaderSkeleton />
      <Card>
        <div className="dt-filter-bar mb-4 flex flex-col gap-2 sm:flex-row">
          <Skeleton className="h-9 flex-1" />
          <Skeleton className="h-9 w-full sm:w-40" />
          <Skeleton className="h-9 w-24" />
        </div>
        <PeopleGridSkeleton count={8} />
      </Card>
    </div>
  );
}
