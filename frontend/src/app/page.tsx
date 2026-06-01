import Link from "next/link";
import { Card } from "@/components/ui/card";
import { KpiStat } from "@/components/ui/kpi-stat";
import { PageHeader } from "@/components/ui/page-header";
import { TradeTable } from "@/components/trades/trade-table";
import { SectorChart } from "@/components/charts/sector-chart";
import { getOverview, getAnalytics, formatPct } from "@/lib/api";
import { Badge } from "@/components/ui/badge";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  let overview;
  let analytics;
  try {
    [overview, analytics] = await Promise.all([getOverview(), getAnalytics()]);
  } catch {
    return (
      <div className="flex flex-col items-center justify-center py-24 text-center">
        <h1 className="text-lg font-semibold">API unavailable</h1>
        <p className="mt-2 max-w-sm text-sm text-terminal-muted">
          Start the backend with{" "}
          <code className="rounded bg-terminal-accent-muted px-1.5 py-0.5 font-mono text-xs text-terminal-accent">
            docker compose up
          </code>
        </p>
      </div>
    );
  }

  const sectorData = analytics.sector_breakdown.slice(0, 6).map((s) => ({
    sector: s.sector,
    trade_count: s.trade_count,
  }));

  return (
    <div className="dt-page">
      <PageHeader
        title="Market Overview"
        description="Public financial disclosure intelligence across politicians and insiders"
        meta={`${overview.trades_last_7_days} disclosures · 7d`}
      />

      <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <div className="stagger-1"><KpiStat label="Total Trades" value={analytics.total_trades.toLocaleString()} /></div>
        <div className="stagger-2"><KpiStat label="Tracked Individuals" value={analytics.total_individuals} /></div>
        <div className="stagger-3"><KpiStat
          label="Avg Disclosure Lag"
          value={`${analytics.avg_disclosure_lag_days}d`}
          subtext="Transaction to public filing"
        /></div>
        <div className="stagger-4"><KpiStat
          label="Top Sector"
          value={analytics.top_sector ?? "—"}
          tone="accent"
        /></div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3 lg:gap-6">
        <Card title="Recently Disclosed" className="lg:col-span-2">
          <TradeTable trades={overview.recent_trades} />
        </Card>
        <Card title="Sector Activity">
          <SectorChart data={sectorData} />
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-2 md:gap-6">
        <Card title="Trending Individuals">
          <ul className="divide-y divide-terminal-border/50">
            {overview.trending_individuals.map((p) => (
              <li key={p.slug} className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0 transition-all duration-300 hover:bg-terminal-accent-muted/10 hover:pl-1">
                <Link
                  href={`/people/${p.slug}`}
                  className="text-sm font-medium text-terminal-accent transition-all duration-300 hover:text-terminal-accent/80 hover:underline"
                >
                  {p.full_name}
                </Link>
                <div className="flex shrink-0 items-center gap-2">
                  <Badge variant={p.person_type === "politician" ? "politician" : "insider"}>
                    {p.person_type}
                  </Badge>
                  {p.win_rate != null && (
                    <span className="text-2xs font-mono tabular-nums text-terminal-muted">
                      WR {formatPct(p.win_rate)}
                    </span>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="Top Performers (30d)">
          <ul className="divide-y divide-terminal-border/50">
            {analytics.performance_leaderboard.slice(0, 5).map((e) => (
              <li key={e.slug} className="flex items-center justify-between py-3 first:pt-0 last:pb-0 transition-all duration-300 hover:bg-terminal-accent-muted/10 hover:pl-1">
                <Link href={`/people/${e.slug}`} className="text-sm text-terminal-accent transition-all duration-300 hover:text-terminal-accent/80 hover:underline">
                  {e.full_name}
                </Link>
                <span className="font-mono text-sm tabular-nums text-terminal-green">
                  +{e.metric_value}%
                </span>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Card title="Largest Disclosed Trades">
        <TradeTable trades={overview.largest_trades} />
      </Card>
    </div>
  );
}
