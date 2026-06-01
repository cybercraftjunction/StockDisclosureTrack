import {
  AnalyticsTablesSkeleton,
  CardSkeleton,
  PageHeaderSkeleton,
} from "@/components/ui/skeleton";

export default function AnalyticsLoading() {
  return (
    <div className="dt-page" aria-busy aria-label="Loading analytics">
      <PageHeaderSkeleton />
      <AnalyticsTablesSkeleton />
      <div className="grid gap-4 lg:grid-cols-2 lg:gap-6">
        <CardSkeleton />
        <CardSkeleton />
      </div>
    </div>
  );
}
