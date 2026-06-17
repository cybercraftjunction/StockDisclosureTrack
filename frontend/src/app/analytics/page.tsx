import Link from "next/link";
import { Card } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { SectorChart } from "@/components/charts/sector-chart";
import { getAnalytics, getConfidenceDistribution, getLagDistribution } from "@/lib/api";
import { cn } from "@/lib/utils";
import { LagBar } from "@/components/ui/lag-bar";
import { sectorColor } from "@/lib/sector-colors";

export const dynamic = "force-dynamic";

function AnalyticsTable({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("overflow-x-auto -mx-1 px-1", className)}>
      <table className="dt-data-table w-full text-xs">{children}</table>
    </div>
  );
}

function ConfidenceBar({ count, max }: { count: number; max: number }) {
  const pct = max > 0 ? (count / max) * 100 : 0;
  return (
    <div className="flex items-center gap-2">
      <div className="h-2 w-24 rounded-dt bg-terminal-border/30 overflow-hidden">
        <div
          className="h-full rounded-dt bg-terminal-accent transition-all duration-500"
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="font-mono tabular-nums text-terminal-muted">{count}</span>
    </div>
  );
}

function LagBarChart({ percentage }: { percentage: number }) {
  return (
    <div className="flex items-center gap-2">
      <div className="h-2 w-24 rounded-dt bg-terminal-border/30 overflow-hidden">
        <div
          className="h-full rounded-dt bg-terminal-violet transition-all duration-500"
          style={{ width: `${percentage}%` }}
        />
      </div>
      <span className="font-mono tabular-nums text-terminal-muted">{percentage}%</span>
    </div>
  );
}

export default async function AnalyticsPage() {
  const [data, confidenceDist, lagDist] = await Promise.all([
    getAnalytics(),
    getConfidenceDistribution(),
    getLagDistribution(),
  ]);

  const sectorChart = data.sector_breakdown.map((s) => ({
    sector: s.sector,
    trade_count: s.trade_count,
  }));

  const maxConfidenceCount = Math.max(...confidenceDist.buckets.map((b) => b.count));

  return (
    <div className="dt-page">
      <PageHeader
        title="Analytics"
        description="Transparency rankings, confidence distribution, and disclosure lag"
      />

      <div className="grid gap-4 lg:grid-cols-2 lg:gap-6">
        <Card title="Transparency Rankings" delay={0.1} glowColor="cyan">
          <AnalyticsTable>
            <thead>
              <tr>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 pr-4 text-right">Score</th>
                <th className="py-2 pr-4 text-right">Avg lag</th>
                <th className="py-2 text-right">Trades</th>
              </tr>
            </thead>
            <tbody className="font-mono">
              {data.transparency_rankings.map((r) => (
                <tr key={r.slug} className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                  <td>
                    <Link
                      href={`/people/${r.slug}`}
                      className="font-sans text-sm font-medium text-terminal-accent transition-all duration-300 hover:text-terminal-accent/80 hover:underline"
                    >
                      {r.full_name}
                    </Link>
                  </td>
                  <td className="text-right tabular-nums text-terminal-green">
                    {r.transparency_score.toFixed(0)}
                  </td>
                  <td className="text-right">
                    <LagBar days={r.avg_lag_days} className="ml-auto" />
                  </td>
                  <td className="text-right text-terminal-muted">{r.trade_count}</td>
                </tr>
              ))}
            </tbody>
          </AnalyticsTable>
        </Card>

        <Card title="Confidence Distribution" delay={0.15} glowColor="violet">
          <p className="px-4 pt-1 pb-2 text-2xs text-terminal-muted">
            Distribution of {confidenceDist.total_positions} inferred positions by confidence level
          </p>
          <div className="px-4 pb-4 space-y-3">
            {confidenceDist.buckets.map((bucket) => (
              <div key={bucket.range_label} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-mono text-terminal-text">{bucket.range_label}</span>
                  <span className="font-mono tabular-nums text-terminal-muted">{bucket.count} positions</span>
                </div>
                <ConfidenceBar count={bucket.count} max={maxConfidenceCount} />
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2 lg:gap-6">
        <Card title="Sector Analytics" delay={0.2}>
          <SectorChart data={sectorChart} />
          <div className="mt-4 space-y-2 border-t border-terminal-border pt-4">
            {data.sector_breakdown.map((s) => (
              <div key={s.sector} className="flex flex-wrap justify-between gap-2 text-xs font-mono transition-all duration-300 hover:pl-1 hover:text-terminal-accent/80">
                <span className="flex items-center gap-1.5 font-medium text-terminal-text">
                  <span
                    className="h-2 w-2 shrink-0 rounded-full"
                    style={{ backgroundColor: sectorColor(s.sector) }}
                    aria-hidden
                  />
                  {s.sector}
                </span>
                <span className="text-terminal-muted">
                  {s.trade_count} trades · {s.buy_count}B / {s.sell_count}S
                </span>
              </div>
            ))}
          </div>
        </Card>

        <Card title="Disclosure Lag Distribution" delay={0.25} glowColor="violet">
          <p className="px-4 pt-1 pb-2 text-2xs text-terminal-muted">
            Distribution of {lagDist.total_trades} trades by disclosure lag
          </p>
          <div className="px-4 pb-4 space-y-3">
            {lagDist.buckets.map((bucket) => (
              <div key={bucket.range_label} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-mono text-terminal-text">{bucket.range_label}</span>
                  <span className="font-mono tabular-nums text-terminal-muted">{bucket.count} trades</span>
                </div>
                <LagBarChart percentage={bucket.percentage} />
              </div>
            ))}
          </div>
          <div className="px-4 pt-3 border-t border-terminal-border">
            <div className="flex items-center justify-between text-2xs text-terminal-muted">
              <span>STOCK Act requires disclosure within 45 days</span>
              <span className="font-mono">{lagDist.total_trades} total trades</span>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
