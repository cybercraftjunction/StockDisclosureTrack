import Link from "next/link";
import { Trade, formatCurrency } from "@/lib/api";
import { Badge } from "@/components/ui/badge";

export function TradeTable({ trades }: { trades: Trade[] }) {
  if (!trades.length) {
    return <p className="text-sm text-terminal-muted py-8 text-center">No trades found.</p>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs font-mono">
        <thead>
          <tr className="text-terminal-muted border-b border-terminal-border text-left">
            <th className="py-2 pr-4">Person</th>
            <th className="py-2 pr-4">Ticker</th>
            <th className="py-2 pr-4">Type</th>
            <th className="py-2 pr-4">Est. Value</th>
            <th className="py-2 pr-4">Tx Date</th>
            <th className="py-2 pr-4">Disclosed</th>
            <th className="py-2">Lag</th>
          </tr>
        </thead>
        <tbody>
          {trades.map((t) => (
            <tr key={t.id} className="border-b border-terminal-border/50 hover:bg-white/5">
              <td className="py-2.5 pr-4">
                <Link href={`/people/${t.individual_slug}`} className="text-terminal-accent hover:underline">
                  {t.individual_name}
                </Link>
                <div className="text-[10px] text-terminal-muted">{t.organization}</div>
              </td>
              <td className="py-2.5 pr-4 font-semibold">{t.ticker}</td>
              <td className="py-2.5 pr-4">
                <Badge variant={t.transaction_type === "buy" ? "buy" : "sell"}>
                  {t.transaction_type}
                </Badge>
              </td>
              <td className="py-2.5 pr-4">{formatCurrency(t.estimated_value)}</td>
              <td className="py-2.5 pr-4 text-terminal-muted">{t.transaction_date}</td>
              <td className="py-2.5 pr-4">{t.disclosure_date}</td>
              <td className="py-2.5">{t.disclosure_lag_days ?? "—"}d</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
