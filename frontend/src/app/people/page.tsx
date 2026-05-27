import Link from "next/link";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { getIndividuals, formatPct } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function PeoplePage({
  searchParams,
}: {
  searchParams: Promise<{ person_type?: string; search?: string }>;
}) {
  const params = await searchParams;
  const people = await getIndividuals({
    person_type: params.person_type,
    search: params.search,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Tracked Individuals</h1>
        <p className="text-sm text-terminal-muted">Politicians and corporate insiders</p>
      </div>

      <Card>
        <form className="flex gap-3 mb-4" method="get">
          <input
            name="search"
            placeholder="Search..."
            defaultValue={params.search}
            className="flex-1 bg-terminal-bg border border-terminal-border rounded px-3 py-2 text-xs"
          />
          <select
            name="person_type"
            defaultValue={params.person_type ?? ""}
            className="bg-terminal-bg border border-terminal-border rounded px-3 py-2 text-xs"
          >
            <option value="">All</option>
            <option value="politician">Politicians</option>
            <option value="insider">Insiders</option>
          </select>
          <button type="submit" className="bg-terminal-accent text-white rounded px-4 py-2 text-xs">
            Search
          </button>
        </form>
        <div className="grid md:grid-cols-2 gap-4">
          {people.map((p) => (
            <Link
              key={p.slug}
              href={`/people/${p.slug}`}
              className="block p-4 rounded border border-terminal-border hover:border-terminal-accent/50 transition-colors"
            >
              <div className="flex justify-between items-start">
                <div>
                  <h3 className="font-medium">{p.full_name}</h3>
                  <p className="text-xs text-terminal-muted mt-1">
                    {p.title} · {p.organization?.name}
                  </p>
                </div>
                <Badge variant={p.person_type === "politician" ? "politician" : "insider"}>
                  {p.person_type}
                </Badge>
              </div>
              <div className="flex gap-4 mt-3 text-[10px] font-mono text-terminal-muted">
                {p.transparency_score != null && (
                  <span>Transparency {Number(p.transparency_score).toFixed(0)}</span>
                )}
                {p.win_rate != null && <span>Win rate {formatPct(p.win_rate)}</span>}
                {p.avg_disclosure_lag_days != null && (
                  <span>Lag {Number(p.avg_disclosure_lag_days)}d</span>
                )}
              </div>
            </Link>
          ))}
        </div>
      </Card>
    </div>
  );
}
