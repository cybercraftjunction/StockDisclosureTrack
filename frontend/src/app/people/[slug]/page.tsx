import { notFound } from "next/navigation";
import { Card } from "@/components/ui/card";
import { TradeTable } from "@/components/trades/trade-table";
import { AllocationChart } from "@/components/charts/allocation-chart";
import { Badge } from "@/components/ui/badge";
import { getIndividual, getIndividualTrades, formatPct } from "@/lib/api";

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
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold">{person.full_name}</h1>
            <Badge variant={person.person_type === "politician" ? "politician" : "insider"}>
              {person.person_type}
            </Badge>
          </div>
          <p className="text-sm text-terminal-muted mt-1">
            {person.title}
            {person.party && ` · ${person.party}`}
            {person.state && ` · ${person.state}`}
            {person.organization && ` · ${person.organization.name}`}
          </p>
          {person.bio && <p className="text-sm mt-3 max-w-2xl text-terminal-muted">{person.bio}</p>}
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card title="Trades">
          <p className="text-xl font-mono font-semibold">{person.trade_count ?? 0}</p>
        </Card>
        <Card title="Transparency">
          <p className="text-xl font-mono font-semibold text-terminal-green">
            {person.transparency_score != null
              ? Number(person.transparency_score).toFixed(0)
              : "—"}
          </p>
        </Card>
        <Card title="Win Rate">
          <p className="text-xl font-mono font-semibold">{formatPct(person.win_rate)}</p>
        </Card>
        <Card title="Avg Disclosure Lag">
          <p className="text-xl font-mono font-semibold">
            {person.avg_disclosure_lag_days != null
              ? `${Number(person.avg_disclosure_lag_days)}d`
              : "—"}
          </p>
        </Card>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card title="Portfolio Allocation (Sector)">
          {allocation.length > 0 ? (
            <AllocationChart data={allocation} />
          ) : (
            <p className="text-sm text-terminal-muted">No portfolio data</p>
          )}
        </Card>
        <Card title="Top Holdings">
          <ul className="space-y-2">
            {person.top_holdings?.map((h) => (
              <li key={h.ticker} className="flex justify-between text-xs font-mono">
                <span>
                  <strong>{h.ticker}</strong> {h.company_name}
                </span>
                <span className="text-terminal-accent">{h.weight_pct}%</span>
              </li>
            )) ?? <p className="text-terminal-muted text-sm">No holdings</p>}
          </ul>
          {(person.concentration_score != null || person.diversification_score != null) && (
            <div className="mt-4 pt-4 border-t border-terminal-border text-[10px] font-mono text-terminal-muted flex gap-4">
              {person.concentration_score != null && (
                <span>Concentration: {person.concentration_score}</span>
              )}
              {person.diversification_score != null && (
                <span>Diversification: {person.diversification_score}</span>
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
