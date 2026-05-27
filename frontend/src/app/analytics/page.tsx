import Link from "next/link";
import { Card } from "@/components/ui/card";
import { SectorChart } from "@/components/charts/sector-chart";
import { getAnalytics, formatPct } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function AnalyticsPage() {
  const data = await getAnalytics();

  const sectorChart = data.sector_breakdown.map((s) => ({
    sector: s.sector,
    trade_count: s.trade_count,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Analytics Dashboard</h1>
        <p className="text-sm text-terminal-muted">
          Transparency rankings · Performance · Sector concentration · Lag analytics
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card title="Transparency Rankings">
          <table className="w-full text-xs font-mono">
            <thead>
              <tr className="text-terminal-muted text-left border-b border-terminal-border">
                <th className="py-2">Name</th>
                <th className="py-2">Score</th>
                <th className="py-2">Avg Lag</th>
                <th className="py-2">Trades</th>
              </tr>
            </thead>
            <tbody>
              {data.transparency_rankings.map((r) => (
                <tr key={r.slug} className="border-b border-terminal-border/40">
                  <td className="py-2">
                    <Link href={`/people/${r.slug}`} className="text-terminal-accent hover:underline">
                      {r.full_name}
                    </Link>
                  </td>
                  <td className="py-2 text-terminal-green">{r.transparency_score.toFixed(0)}</td>
                  <td className="py-2">{r.avg_lag_days}d</td>
                  <td className="py-2 text-terminal-muted">{r.trade_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>

        <Card title="Performance Leaderboard (30d)">
          <table className="w-full text-xs font-mono">
            <thead>
              <tr className="text-terminal-muted text-left border-b border-terminal-border">
                <th className="py-2">#</th>
                <th className="py-2">Name</th>
                <th className="py-2">Return</th>
              </tr>
            </thead>
            <tbody>
              {data.performance_leaderboard.map((e) => (
                <tr key={e.slug} className="border-b border-terminal-border/40">
                  <td className="py-2 text-terminal-muted">{e.rank}</td>
                  <td className="py-2">
                    <Link href={`/people/${e.slug}`} className="text-terminal-accent hover:underline">
                      {e.full_name}
                    </Link>
                  </td>
                  <td className={`py-2 ${e.metric_value >= 0 ? "text-terminal-green" : "text-terminal-red"}`}>
                    {e.metric_value >= 0 ? "+" : ""}
                    {e.metric_value}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card title="Sector Analytics">
          <SectorChart data={sectorChart} />
          <div className="mt-4 space-y-2">
            {data.sector_breakdown.map((s) => (
              <div key={s.sector} className="flex justify-between text-xs font-mono">
                <span>{s.sector}</span>
                <span className="text-terminal-muted">
                  {s.trade_count} trades · {s.buy_count}B / {s.sell_count}S
                  {s.avg_return_30d != null && ` · ${formatPct(s.avg_return_30d)} avg`}
                </span>
              </div>
            ))}
          </div>
        </Card>

        <Card title="Disclosure Lag Analytics">
          <table className="w-full text-xs font-mono">
            <thead>
              <tr className="text-terminal-muted text-left border-b border-terminal-border">
                <th className="py-2">Name</th>
                <th className="py-2">Avg</th>
                <th className="py-2">Median</th>
              </tr>
            </thead>
            <tbody>
              {data.lag_summary.map((l) => (
                <tr key={l.slug} className="border-b border-terminal-border/40">
                  <td className="py-2">
                    <Link href={`/people/${l.slug}`} className="text-terminal-accent hover:underline">
                      {l.full_name}
                    </Link>
                  </td>
                  <td className="py-2">{l.avg_lag_days}d</td>
                  <td className="py-2 text-terminal-muted">{l.median_lag_days}d</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>
    </div>
  );
}
