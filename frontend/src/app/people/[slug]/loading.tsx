import { KpiRowSkeleton, TradeTableSkeleton, Skeleton } from "@/components/ui/skeleton";

export default function ProfileLoading() {
  return (
    <div className="dt-page" aria-busy aria-label="Loading profile">
      <div className="space-y-3">
        <div className="flex items-center gap-3">
          <Skeleton className="h-8 w-56" />
          <Skeleton className="h-5 w-20" />
        </div>
        <Skeleton className="h-4 w-80 max-w-full" />
        <Skeleton className="h-16 w-full max-w-2xl" />
      </div>
      <KpiRowSkeleton />
      <div className="grid gap-4 lg:grid-cols-2 lg:gap-6">
        <div className="rounded-dt-lg border border-terminal-border bg-terminal-panel p-4">
          <Skeleton className="h-3 w-40" />
          <Skeleton className="mt-4 h-[260px] w-full rounded-dt" />
        </div>
        <div className="rounded-dt-lg border border-terminal-border bg-terminal-panel p-4">
          <Skeleton className="h-3 w-28" />
          <div className="mt-4 space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-4 w-full" />
            ))}
          </div>
        </div>
      </div>
      <div className="rounded-dt-lg border border-terminal-border bg-terminal-panel p-4">
        <Skeleton className="mb-4 h-3 w-24" />
        <TradeTableSkeleton rows={10} />
      </div>
    </div>
  );
}
