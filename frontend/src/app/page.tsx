import Link from "next/link";
import { Card } from "@/components/ui/card";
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
      <div className="text-center py-20">
        <h1 className="text-xl font-semibold mb-2">API Unavailable</h1>
        <p className="text-terminal-muted text-sm">
          Start the backend: <code className="text-terminal-accent">docker compose up</code>
        </p>
      </div>
    );
  }

  const sectorData = analytics.sector_breakdown.slice(0, 6).map((s) => ({
    sector: s.sector,
    trade_count: s.trade_count,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Market Overview</h1>
        <p className="text-sm text-terminal-muted mt-1">
          Public financial disclosure intelligence · {overview.trades_last_7_days} trades disclosed (7d)
        </p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card title="Total Trades">
          <p className="text-2xl font-mono font-semibold">{analytics.total_trades}</p>
        </Card>
        <Card title="Tracked Individuals">
          <p className="text-2xl font-mono font-semibold">{analytics.total_individuals}</p>
        </Card>
        <Card title="Avg Disclosure Lag">
          <p className="text-2xl font-mono font-semibold">{analytics.avg_disclosure_lag_days}d</p>
        </Card>
        <Card title="Top Sector">
          <p className="text-2xl font-mono font-semibold text-terminal-accent">
            {analytics.top_sector ?? "—"}
          </p>
        </Card>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <Card title="Recently Disclosed" className="lg:col-span-2">
          <TradeTable trades={overview.recent_trades} />
        </Card>
        <Card title="Sector Activity">
          <SectorChart data={sectorData} />
        </Card>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <Card title="Trending Individuals">
          <ul className="space-y-3">
            {overview.trending_individuals.map((p) => (
              <li key={p.slug} className="flex items-center justify-between">
                <Link href={`/people/${p.slug}`} className="text-sm text-terminal-accent hover:underline">
                  {p.full_name}
                </Link>
                <div className="flex gap-2 items-center">
                  <Badge variant={p.person_type === "politician" ? "politician" : "insider"}>
                    {p.person_type}
                  </Badge>
                  {p.win_rate != null && (
                    <span className="text-xs font-mono text-terminal-muted">
                      WR {formatPct(p.win_rate)}
                    </span>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </Card>
        <Card title="Top Performers (30d)">
          <ul className="space-y-3">
            {analytics.performance_leaderboard.slice(0, 5).map((e) => (
              <li key={e.slug} className="flex justify-between text-sm">
                <Link href={`/people/${e.slug}`} className="text-terminal-accent hover:underline">
                  {e.full_name}
                </Link>
                <span className="font-mono text-terminal-green">+{e.metric_value}%</span>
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
