import { notFound } from "next/navigation";
import { Card } from "@/components/ui/card";
import { KpiStat } from "@/components/ui/kpi-stat";
import { TradeTable } from "@/components/trades/trade-table";
import { AllocationChart } from "@/components/charts/allocation-chart";
import { Badge } from "@/components/ui/badge";
import { getIndividual, getIndividualTrades, formatPct } from "@/lib/api";
import { sectorColor } from "@/lib/sector-colors";

export const dynamic = "force-dynamic";

export default async function ProfilePage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  let person;
  let trades;
  try {
    person = await getIndividual(slug);
    trades = await getIndividualTrades(slug);
  } catch {
    notFound();
  }

  const allocation =
    person.sector_exposure?.map((s) => ({
      name: s.sector,
      value: s.weight_pct,
    })) ?? [];

  return (
    <div className="dt-page">
      <header className="space-y-3 animate-fade-in">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-semibold tracking-tight transition-all duration-300 hover:text-glow">{person.full_name}</h1>
          <Badge variant={person.person_type === "politician" ? "politician" : "insider"}>
            {person.person_type}
          </Badge>
        </div>
        <p className="text-sm text-terminal-text-secondary">
          {person.title}
          {person.party && ` · ${person.party}`}
          {person.state && ` · ${person.state}`}
          {person.organization && ` · ${person.organization.name}`}
        </p>
        {person.bio && (
          <p className="max-w-2xl text-sm leading-relaxed text-terminal-muted">{person.bio}</p>
        )}
      </header>

      <div className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        <div className="stagger-1"><KpiStat label="Trades" value={person.trade_count ?? 0} /></div>
        <div className="stagger-2"><KpiStat
          label="Transparency"
          value={
            person.transparency_score != null
              ? Number(person.transparency_score).toFixed(0)
              : "—"
          }
          tone="positive"
        /></div>
        <div className="stagger-3"><KpiStat label="Win Rate" value={formatPct(person.win_rate)} /></div>
        <div className="stagger-4"><KpiStat
          label="Avg Disclosure Lag"
          value={
            person.avg_disclosure_lag_days != null
              ? `${Number(person.avg_disclosure_lag_days)}d`
              : "—"
          }
        /></div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2 lg:gap-6">
        <Card title="Portfolio Allocation (Sector)">
          {allocation.length > 0 ? (
            <AllocationChart data={allocation} />
          ) : (
            <p className="py-8 text-center text-sm text-terminal-muted">No portfolio data</p>
          )}
        </Card>
        <Card title="Top Holdings">
          <ul className="divide-y divide-terminal-border/50">
            {person.top_holdings?.map((h) => (
              <li key={h.ticker} className="flex items-center justify-between gap-2 py-2.5 first:pt-0">
                <span className="flex min-w-0 items-center gap-2 truncate text-xs">
                  <span className="dt-ticker shrink-0">{h.ticker}</span>
                  {h.sector && (
                    <span
                      className="h-1.5 w-1.5 shrink-0 rounded-full"
                      style={{ backgroundColor: sectorColor(h.sector) }}
                      title={h.sector}
                      aria-hidden
                    />
                  )}
                  <span className="truncate font-sans text-terminal-muted">{h.company_name}</span>
                </span>
                <span className="shrink-0 font-mono text-xs tabular-nums text-terminal-accent">
                  {h.weight_pct}%
                </span>
              </li>
            )) ?? (
              <li className="py-6 text-center text-sm text-terminal-muted">No holdings</li>
            )}
          </ul>
          {(person.concentration_score != null || person.diversification_score != null) && (
            <div className="mt-4 flex flex-wrap gap-4 border-t border-terminal-border pt-4 text-2xs font-mono text-terminal-muted">
              {person.concentration_score != null && (
                <span>Concentration {person.concentration_score}</span>
              )}
              {person.diversification_score != null && (
                <span>Diversification {person.diversification_score}</span>
              )}
            </div>
          )}
        </Card>
      </div>

      <Card title="Trade History">
        <TradeTable trades={trades.items} />
      </Card>
    </div>
  );
}
