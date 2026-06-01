import Link from "next/link";
import { Card } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { SectorChart } from "@/components/charts/sector-chart";
import { getAnalytics, formatPct } from "@/lib/api";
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

export default async function AnalyticsPage() {
  const data = await getAnalytics();

  const sectorChart = data.sector_breakdown.map((s) => ({
    sector: s.sector,
    trade_count: s.trade_count,
  }));

  return (
    <div className="dt-page">
      <PageHeader
        title="Analytics"
        description="Transparency rankings, performance, sector concentration, and disclosure lag"
      />

      <div className="grid gap-4 lg:grid-cols-2 lg:gap-6">
        <Card title="Transparency Rankings">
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

        <Card title="Performance Leaderboard (30d)">
          <AnalyticsTable>
            <thead>
              <tr>
                <th className="py-2 w-8">#</th>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 text-right">Return</th>
              </tr>
            </thead>
            <tbody className="font-mono">
              {data.performance_leaderboard.map((e) => (
                <tr key={e.slug} className="transition-all duration-300 hover:bg-terminal-accent-muted/10 hover:shadow-neon-accent">
                  <td className="text-terminal-muted">{e.rank}</td>
                  <td>
                    <Link
                      href={`/people/${e.slug}`}
                      className="font-sans text-sm font-medium text-terminal-accent transition-all duration-300 hover:text-terminal-accent/80 hover:underline"
                    >
                      {e.full_name}
                    </Link>
                  </td>
                  <td
                    className={cn(
                      "text-right tabular-nums",
                      e.metric_value >= 0 ? "text-terminal-green" : "text-terminal-red"
                    )}
                  >
                    {e.metric_value >= 0 ? "+" : ""}
                    {e.metric_value}%
                  </td>
                </tr>
              ))}
            </tbody>
          </AnalyticsTable>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2 lg:gap-6">
        <Card title="Sector Analytics">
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
                  {s.avg_return_30d != null && ` · ${formatPct(s.avg_return_30d)} avg`}
                </span>
              </div>
            ))}
          </div>
        </Card>

        <Card title="Disclosure Lag">
          <AnalyticsTable>
            <thead>
              <tr>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 pr-4 text-right">Avg lag</th>
                <th className="py-2 text-right">Median</th>
              </tr>
            </thead>
            <tbody className="font-mono">
              {data.lag_summary.map((l) => (
                <tr key={l.slug} className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                  <td>
                    <Link
                      href={`/people/${l.slug}`}
                      className="font-sans text-sm font-medium text-terminal-accent transition-all duration-300 hover:text-terminal-accent/80 hover:underline"
                    >
                      {l.full_name}
                    </Link>
                  </td>
                  <td className="text-right">
                    <LagBar days={l.avg_lag_days} className="ml-auto" />
                  </td>
                  <td className="text-right">
                    <LagBar days={l.median_lag_days} className="ml-auto" />
                  </td>
                </tr>
              ))}
            </tbody>
          </AnalyticsTable>
        </Card>
      </div>
    </div>
  );
}
