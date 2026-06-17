import { notFound } from "next/navigation";
import Link from "next/link";
import { getPoliticianPositionDetail, getIndividual } from "@/lib/api";
import { PositionDetail } from "@/components/portfolio/position-detail";
import { PageHeader } from "@/components/ui/page-header";

export const dynamic = "force-dynamic";

export default async function PositionDetailPage({
  params,
}: {
  params: Promise<{ slug: string; ticker: string }>;
}) {
  const { slug, ticker } = await params;

  const [individual, positionDetail] = await Promise.all([
    getIndividual(slug).catch(() => null),
    getPoliticianPositionDetail(slug, ticker).catch(() => null),
  ]);

  if (!individual || !positionDetail) {
    notFound();
  }

  return (
    <div className="space-y-6">
      <div className="mb-4">
        <Link
          href={`/people/${slug}`}
          className="text-xs text-terminal-accent hover:underline"
        >
          ← Back to {individual.full_name}
        </Link>
      </div>

      <PageHeader
        title={`${ticker} Position Detail`}
        description={`Inference details for ${individual.full_name}`}
      />

      <PositionDetail position={positionDetail} />
    </div>
  );
}
