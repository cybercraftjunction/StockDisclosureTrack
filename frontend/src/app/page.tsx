import Link from "next/link";
import { Card } from "@/components/ui/card";
import { KpiStat } from "@/components/ui/kpi-stat";
import { PageHeader } from "@/components/ui/page-header";
import { TradeTable } from "@/components/trades/trade-table";
import { SectorChart } from "@/components/charts/sector-chart";
import { getOverview, getAnalytics, getHighConfidenceExposures } from "@/lib/api";
import { StaggerContainer, StaggerItem } from "@/components/ui/stagger-container";

export const dynamic = "force-dynamic";

function statusColor(status: string): string {
  switch (status) {
    case "VERY_LIKELY_ACTIVE":
      return "var(--terminal-green)";
    case "LIKELY_ACTIVE":
      return "var(--terminal-green, #22c55e)";
    case "UNCERTAIN":
      return "var(--terminal-yellow)";
    case "LIKELY_EXITED":
      return "var(--terminal-orange, #d97706)";
    case "PRESUMED_EXITED":
      return "var(--terminal-red)";
    default:
      return "var(--terminal-muted)";
  }
}

function statusLabel(status: string): string {
  return status
    .replace(/_/g, " ")
    .toLowerCase()
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export default async function HomePage() {
  let overview;
  let analytics;
  let exposures;
  try {
    [overview, analytics, exposures] = await Promise.all([
      getOverview(),
      getAnalytics(),
      getHighConfidenceExposures(10),
    ]);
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
        title="Congressional Exposure Intelligence"
        description="Disclosure-derived position inference across politicians and insiders"
        meta={`${overview.trades_last_7_days} disclosures · 7d`}
      />

      <StaggerContainer className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <StaggerItem><KpiStat label="Tracked Individuals" value={analytics.total_individuals} delay={0.05} /></StaggerItem>
        <StaggerItem><KpiStat
          label="Avg Disclosure Lag"
          value={`${analytics.avg_disclosure_lag_days}d`}
          subtext="Transaction to public filing"
          delay={0.1}
        /></StaggerItem>
        <StaggerItem><KpiStat
          label="Top Sector"
          value={analytics.top_sector ?? "—"}
          tone="accent"
          delay={0.15}
        /></StaggerItem>
        <StaggerItem><KpiStat
          label="Total Trades"
          value={analytics.total_trades}
          delay={0.2}
        /></StaggerItem>
      </StaggerContainer>

      <div className="grid gap-4 lg:grid-cols-3 lg:gap-6">
        <Card title="Recently Disclosed" className="lg:col-span-2" delay={0.1}>
          <TradeTable trades={overview.recent_trades} />
        </Card>
        <Card title="Sector Activity" delay={0.15}>
          <SectorChart data={sectorData} />
        </Card>
      </div>

      <div className="grid gap-4 md:grid-cols-2 md:gap-6">
        <Card title="High Conviction Exposure Signals" delay={0.15} glowColor="cyan">
          <p className="px-4 pt-1 pb-2 text-2xs text-terminal-muted">
            Positions with confidence ≥ 70% based on disclosure analysis
          </p>
          <ul className="divide-y divide-terminal-border/50 px-4 pb-4">
            {exposures.positions.slice(0, 8).map((pos) => (
              <li key={`${pos.slug}-${pos.ticker}`} className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                <Link
                  href={`/people/${pos.slug}/positions/${pos.ticker}`}
                  className="flex items-center justify-between gap-3 py-2.5"
                >
                  <div className="flex flex-col gap-0.5 min-w-0">
                    <span className="text-sm font-medium text-terminal-accent truncate hover:underline">
                      {pos.full_name}
                    </span>
                    <span className="text-2xs text-terminal-muted">{pos.company_name.slice(0, 40)}</span>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className="dt-ticker text-xs">{pos.ticker}</span>
                    <span
                      className="font-mono text-2xs font-bold tabular-nums"
                      style={{ color: statusColor(pos.status) }}
                    >
                      {pos.confidence_score}%
                    </span>
                    <span
                      className="font-mono text-2xs uppercase tracking-wider"
                      style={{ color: statusColor(pos.status) }}
                    >
                      {statusLabel(pos.status).split(" ").slice(0, 2).join(" ")}
                    </span>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </Card>

        <Card title="Sector Intelligence" delay={0.2} glowColor="violet">
          <p className="px-4 pt-1 pb-2 text-2xs text-terminal-muted">
            Trade activity by sector from disclosed transactions
          </p>
          <div className="px-4 pb-4 space-y-2">
            {analytics.sector_breakdown.slice(0, 8).map((s) => (
              <div
                key={s.sector}
                className="flex items-center justify-between gap-2 text-xs font-mono transition-all duration-300 hover:pl-1 hover:text-terminal-accent/80"
              >
                <span className="font-medium text-terminal-text truncate">{s.sector}</span>
                <div className="flex items-center gap-3 shrink-0">
                  <span className="text-terminal-muted">{s.trade_count} trades</span>
                  <span className="text-terminal-green">{s.buy_count}B</span>
                  <span className="text-terminal-red">{s.sell_count}S</span>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
