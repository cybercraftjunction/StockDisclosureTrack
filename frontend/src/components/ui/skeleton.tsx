"use client";

import { cn } from "@/lib/utils";

export function Skeleton({ className, variant = "default" }: { className?: string; variant?: "default" | "neon" }) {
  return (
    <div
      className={cn(
        "rounded-dt bg-terminal-border/50",
        variant === "neon" && "animate-shimmer",
        variant === "default" && "animate-pulse",
        className,
      )}
      aria-hidden
    />
  );
}

export function KpiRowSkeleton({ count = 4 }: { count?: number }) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          className="rounded-dt-xl border border-terminal-border bg-terminal-panel p-4"
        >
          <Skeleton className="h-3 w-20" />
          <Skeleton variant="neon" className="mt-3 h-8 w-24" />
        </div>
      ))}
    </div>
  );
}

export function PageHeaderSkeleton() {
  return (
    <div className="space-y-2">
      <Skeleton variant="neon" className="h-7 w-48" />
      <Skeleton className="h-4 w-72 max-w-full" />
    </div>
  );
}

export function TradeTableSkeleton({ rows = 8 }: { rows?: number }) {
  return (
    <div className="space-y-2" aria-busy aria-label="Loading trades">
      <div className="flex gap-4 border-b border-terminal-border pb-2">
        {["Person", "Ticker", "Type", "Value", "Dates", "Lag"].map((h) => (
          <Skeleton key={h} className="h-3 flex-1 max-w-[80px]" />
        ))}
      </div>
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="flex gap-4 py-2">
          <Skeleton className="h-4 w-[28%]" />
          <Skeleton variant="neon" className="h-4 w-[12%]" />
          <Skeleton className="h-4 w-[10%]" />
          <Skeleton className="h-4 w-[14%]" />
          <Skeleton className="h-4 w-[18%]" />
          <Skeleton className="h-4 w-[10%]" />
        </div>
      ))}
    </div>
  );
}

export function CardSkeleton({ className }: { className?: string }) {
  return (
    <div
      className={cn(
        "rounded-dt-xl border border-terminal-border bg-terminal-panel p-4",
        className,
      )}
    >
      <Skeleton className="h-3 w-32" />
      <Skeleton variant="neon" className="mt-4 h-[220px] w-full rounded-dt" />
    </div>
  );
}

export function PeopleGridSkeleton({ count = 6 }: { count?: number }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          className="rounded-dt-xl border border-terminal-border bg-terminal-bg/30 p-4"
        >
          <Skeleton className="h-5 w-40" />
          <Skeleton className="mt-2 h-3 w-full" />
          <div className="mt-3 flex gap-3">
            <Skeleton className="h-3 w-16" />
            <Skeleton variant="neon" className="h-3 w-16" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function AnalyticsTablesSkeleton() {
  return (
    <div className="grid gap-4 lg:grid-cols-2 lg:gap-6">
      <CardSkeleton />
      <CardSkeleton />
    </div>
  );
}
