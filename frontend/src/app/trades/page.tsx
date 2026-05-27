import Link from "next/link";
import { Card } from "@/components/ui/card";
import { TradeTable } from "@/components/trades/trade-table";
import { getTrades } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function TradesPage({
  searchParams,
}: {
  searchParams: Promise<{
    search?: string;
    sector?: string;
    transaction_type?: string;
    person_type?: string;
    page?: string;
  }>;
}) {
  const params = await searchParams;
  const page = Number(params.page) || 1;
  const data = await getTrades({
    search: params.search,
    sector: params.sector,
    transaction_type: params.transaction_type,
    person_type: params.person_type,
    page,
    page_size: 25,
    sort_by: "disclosure_date",
    sort_order: "desc",
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Trade Feed</h1>
        <p className="text-sm text-terminal-muted">{data.total} disclosed transactions</p>
      </div>

      <Card>
        <form className="grid md:grid-cols-5 gap-3 mb-4" method="get">
          <input
            name="search"
            placeholder="Search name or ticker..."
            defaultValue={params.search}
            className="bg-terminal-bg border border-terminal-border rounded px-3 py-2 text-xs font-mono"
          />
          <select
            name="transaction_type"
            defaultValue={params.transaction_type ?? ""}
            className="bg-terminal-bg border border-terminal-border rounded px-3 py-2 text-xs"
          >
            <option value="">All types</option>
            <option value="buy">Buy</option>
            <option value="sell">Sell</option>
            <option value="partial_sale">Partial Sale</option>
            <option value="option">Option</option>
          </select>
          <select
            name="person_type"
            defaultValue={params.person_type ?? ""}
            className="bg-terminal-bg border border-terminal-border rounded px-3 py-2 text-xs"
          >
            <option value="">All people</option>
            <option value="politician">Politicians</option>
            <option value="insider">Insiders</option>
          </select>
          <input
            name="sector"
            placeholder="Sector..."
            defaultValue={params.sector}
            className="bg-terminal-bg border border-terminal-border rounded px-3 py-2 text-xs"
          />
          <button
            type="submit"
            className="bg-terminal-accent text-white rounded px-4 py-2 text-xs font-medium hover:opacity-90"
          >
            Filter
          </button>
        </form>
        <TradeTable trades={data.items} />
        <div className="flex justify-between items-center mt-4 pt-4 border-t border-terminal-border">
          <span className="text-xs text-terminal-muted font-mono">
            Page {data.page} of {data.pages}
          </span>
          <div className="flex gap-2">
            {page > 1 && (
              <Link
                href={`/trades?${new URLSearchParams({ ...params, page: String(page - 1) } as Record<string, string>)}`}
                className="text-xs px-3 py-1 border border-terminal-border rounded hover:bg-white/5"
              >
                Previous
              </Link>
            )}
            {page < data.pages && (
              <Link
                href={`/trades?${new URLSearchParams({ ...params, page: String(page + 1) } as Record<string, string>)}`}
                className="text-xs px-3 py-1 border border-terminal-border rounded hover:bg-white/5"
              >
                Next
              </Link>
            )}
          </div>
        </div>
      </Card>
    </div>
  );
}
