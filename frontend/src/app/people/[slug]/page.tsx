import { notFound } from "next/navigation";
import { Card } from "@/components/ui/card";
import { KpiStat } from "@/components/ui/kpi-stat";
import { TradeTable } from "@/components/trades/trade-table";
import { PageHeader } from "@/components/ui/page-header";
import { PortfolioSection } from "@/components/portfolio/portfolio-section";
import { getIndividual, getIndividualTrades, getPoliticianPositions } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function ProfilePage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  let person;
  let trades;
  let portfolio;
  try {
    [person, trades, portfolio] = await Promise.all([
      getIndividual(slug),
      getIndividualTrades(slug),
      getPoliticianPositions(slug).catch(() => null),
    ]);
  } catch {
    notFound();
  }

  return (
    <div className="dt-page">
      <PageHeader
        title={person.full_name}
        description={
          `${person.title ?? ""}${person.party ? ` · ${person.party}` : ""}${person.state ? ` · ${person.state}` : ""}${person.organization?.name ? ` · ${person.organization.name}` : ""}`
        }
      />

      <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <KpiStat label="Trades" value={person.trade_count ?? 0} delay={0} />
        <KpiStat
          label="Transparency"
          value={
            person.transparency_score != null
              ? Number(person.transparency_score).toFixed(0)
              : "—"
          }
          tone="positive"
          delay={0.05}
        />
        <KpiStat
          label="Avg Disclosure Lag"
          value={
            person.avg_disclosure_lag_days != null
              ? `${Number(person.avg_disclosure_lag_days)}d`
              : "—"
          }
          delay={0.1}
        />
        <KpiStat
          label="Inferred Positions"
          value={portfolio?.positions?.length ?? 0}
          tone="accent"
          delay={0.15}
        />
      </div>

      <PortfolioSection
        data={portfolio}
        slug={slug}
      />

      <Card title="Trade History" delay={0.2}>
        <TradeTable trades={trades.items} />
      </Card>
    </div>
  );
}
