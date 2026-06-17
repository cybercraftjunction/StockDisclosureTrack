import Link from "next/link";
import { Trade, formatAmountRange } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { LagBar } from "@/components/ui/lag-bar";
import { sectorColor } from "@/lib/sector-colors";

function txBadgeVariant(type: string): "buy" | "sell" | "neutral" {
  if (type === "buy") return "buy";
  if (type === "sell" || type === "partial_sale") return "sell";
  return "neutral";
}

function SectorLabel({ sector }: { sector: string }) {
  const color = sectorColor(sector);
  return (
    <div className="mt-0.5 flex max-w-[180px] items-center gap-1 truncate font-sans text-2xs text-terminal-muted">
      <span
        className="h-1.5 w-1.5 shrink-0 rounded-full"
        style={{ backgroundColor: color }}
        aria-hidden
      />
      <span className="truncate">{sector}</span>
    </div>
  );
}

export function TradeTable({ trades }: { trades: Trade[] }) {
  if (!trades.length) {
    return (
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <p className="text-sm font-medium text-terminal-text">No trades found</p>
        <p className="mt-1 text-xs text-terminal-muted">
          Adjust filters or check back after the next sync.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto -mx-1 px-1">
      <table className="dt-data-table w-full min-w-[760px] text-xs">
        <thead>
          <tr className="text-left">
            <th className="py-2 pr-4">Person</th>
            <th className="py-2 pr-4">Ticker</th>
            <th className="py-2 pr-4">Type</th>
            <th className="py-2 pr-4 text-right">Amount Range</th>
            <th className="py-2 pr-4">Executed</th>
            <th className="py-2 pr-4">Disclosed</th>
            <th className="py-2 pr-4 text-right">Lag</th>
            <th className="py-2 text-right">Filing</th>
          </tr>
        </thead>
        <tbody className="font-mono">
          {trades.map((t) => (
            <tr key={t.id}>
              <td>
                <Link
                  href={`/people/${t.individual_slug}`}
                  className="font-sans text-sm font-medium text-terminal-accent hover:underline transition-all duration-300 hover:text-terminal-accent/80"
                >
                  {t.individual_name}
                </Link>
                {t.organization && (
                  <div className="mt-0.5 max-w-[180px] truncate font-sans text-2xs text-terminal-muted">
                    {t.organization}
                  </div>
                )}
              </td>
              <td>
                <span className="dt-ticker neon-glow rounded px-1 transition-all duration-300 hover:shadow-neon-accent-strong">{t.ticker}</span>
                {t.sector && <SectorLabel sector={t.sector} />}
              </td>
              <td>
                <Badge variant={txBadgeVariant(t.transaction_type)}>{t.transaction_type}</Badge>
              </td>
              <td className="text-right tabular-nums">{formatAmountRange(t.amount_min, t.amount_max)}</td>
              <td className="text-terminal-text-secondary tabular-nums">{t.transaction_date}</td>
              <td className="tabular-nums">{t.disclosure_date}</td>
              <td className="text-right">
                <LagBar days={t.disclosure_lag_days} />
              </td>
              <td className="text-right">
                {t.source_url ? (
                  <a
                    href={t.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-terminal-accent hover:underline transition-colors duration-200"
                  >
                    View
                  </a>
                ) : (
                  <span className="text-terminal-muted">—</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
