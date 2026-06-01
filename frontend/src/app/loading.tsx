import {
  AnalyticsTablesSkeleton,
  CardSkeleton,
  KpiRowSkeleton,
  PageHeaderSkeleton,
  TradeTableSkeleton,
} from "@/components/ui/skeleton";

export default function Loading() {
  return (
    <div className="dt-page" aria-busy aria-label="Loading page">
      <PageHeaderSkeleton />
      <KpiRowSkeleton />
      <div className="grid gap-4 lg:grid-cols-3 lg:gap-6">
        <div className="rounded-dt-lg border border-terminal-border bg-terminal-panel p-4 lg:col-span-2">
          <TradeTableSkeleton rows={6} />
        </div>
        <CardSkeleton />
      </div>
      <AnalyticsTablesSkeleton />
    </div>
  );
}
