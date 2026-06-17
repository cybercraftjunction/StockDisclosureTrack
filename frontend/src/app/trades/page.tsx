import Link from "next/link";
import { Card } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { TradeTable } from "@/components/trades/trade-table";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/input";
import { getTrades } from "@/lib/api";
import { cn } from "@/lib/utils";

const pagerLink =
  "inline-flex items-center justify-center rounded-dt border border-terminal-border bg-terminal-panel px-3 py-1.5 text-xs font-medium text-terminal-text transition-all duration-300 hover:bg-terminal-panel-elevated hover:shadow-neon-accent";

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

  const queryBase = {
    ...(params.search && { search: params.search }),
    ...(params.sector && { sector: params.sector }),
    ...(params.transaction_type && { transaction_type: params.transaction_type }),
    ...(params.person_type && { person_type: params.person_type }),
  };

  return (
    <div className="dt-page">
      <PageHeader
        title="Trade Feed"
        description="Filter and scan disclosed transactions"
        meta={`${data.total.toLocaleString()} total`}
      />

      <Card delay={0.05}>
        <form
          className="dt-filter-bar sticky top-[3.75rem] z-40 mb-4 grid bg-terminal-panel/80 backdrop-blur-xl sm:grid-cols-2 lg:grid-cols-5"
          method="get"
        >
          <Input name="search" placeholder="Name or ticker…" defaultValue={params.search} />
          <Select name="transaction_type" defaultValue={params.transaction_type ?? ""}>
            <option value="">All types</option>
            <option value="buy">Buy</option>
            <option value="sell">Sell</option>
            <option value="partial_sale">Partial sale</option>
            <option value="option">Option</option>
          </Select>
          <Select name="person_type" defaultValue={params.person_type ?? ""}>
            <option value="">All people</option>
            <option value="politician">Politicians</option>
            <option value="insider">Insiders</option>
          </Select>
          <Input name="sector" placeholder="Sector…" defaultValue={params.sector} />
          <Button type="submit" variant="neon" className="w-full sm:col-span-2 lg:col-span-1">
            Apply filters
          </Button>
        </form>

        <TradeTable trades={data.items} />

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-terminal-border pt-4">
          <span className="text-2xs font-mono text-terminal-muted">
            Page {data.page} of {data.pages}
          </span>
          <div className="flex gap-2">
            {page > 1 && (
              <Link
                href={`/trades?${new URLSearchParams({ ...queryBase, page: String(page - 1) })}`}
                className={cn(pagerLink)}
              >
                Previous
              </Link>
            )}
            {page < data.pages && (
              <Link
                href={`/trades?${new URLSearchParams({ ...queryBase, page: String(page + 1) })}`}
                className={cn(pagerLink)}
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
