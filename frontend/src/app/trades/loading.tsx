import { Card } from "@/components/ui/card";
import { PageHeaderSkeleton, TradeTableSkeleton } from "@/components/ui/skeleton";
import { Skeleton } from "@/components/ui/skeleton";

export default function TradesLoading() {
  return (
    <div className="dt-page" aria-busy aria-label="Loading trade feed">
      <PageHeaderSkeleton />
      <Card>
        <div className="dt-filter-bar mb-4 grid sm:grid-cols-2 lg:grid-cols-5">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-9 w-full" />
          ))}
        </div>
        <TradeTableSkeleton rows={12} />
        <div className="mt-4 flex justify-between border-t border-terminal-border pt-4">
          <Skeleton className="h-4 w-24" />
          <div className="flex gap-2">
            <Skeleton className="h-8 w-20" />
            <Skeleton className="h-8 w-16" />
          </div>
        </div>
      </Card>
    </div>
  );
}
