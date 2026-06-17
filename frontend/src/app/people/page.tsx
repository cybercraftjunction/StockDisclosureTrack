import Link from "next/link";
import { Card } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/input";
import { getIndividuals } from "@/lib/api";
import { StaggerContainer, StaggerItem } from "@/components/ui/stagger-container";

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
    <div className="dt-page">
      <PageHeader
        title="Tracked Individuals"
        description="Politicians and corporate insiders in the disclosure dataset"
        meta={`${people.length} profiles`}
      />

      <Card delay={0.05}>
        <form className="dt-filter-bar mb-4 flex flex-col sm:flex-row" method="get">
          <Input name="search" placeholder="Search by name…" defaultValue={params.search} className="flex-1" />
          <Select name="person_type" defaultValue={params.person_type ?? ""} className="sm:w-40">
            <option value="">All types</option>
            <option value="politician">Politicians</option>
            <option value="insider">Insiders</option>
          </Select>
          <Button type="submit" variant="neon">Search</Button>
        </form>

        <StaggerContainer className="grid gap-3 sm:grid-cols-2" staggerDelay={0.03}>
          {people.map((p) => (
            <StaggerItem key={p.slug}>
              <Link
                href={`/people/${p.slug}`}
                className="group block rounded-dt-xl border border-terminal-border bg-terminal-bg/30 p-4 transition-all duration-300 hover:border-terminal-accent/40 hover:bg-terminal-accent-muted/20 hover:shadow-neon-accent hover:-translate-y-0.5"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <h3 className="truncate font-medium text-terminal-text group-hover:text-terminal-accent">
                      {p.full_name}
                    </h3>
                    <p className="mt-1 truncate text-xs text-terminal-muted">
                      {p.title}
                      {p.organization?.name && ` · ${p.organization.name}`}
                    </p>
                  </div>
                  <Badge variant={p.person_type === "politician" ? "politician" : "insider"}>
                    {p.person_type}
                  </Badge>
                </div>
                <div className="mt-3 flex flex-wrap gap-3 text-2xs font-mono text-terminal-muted">
                  {p.transparency_score != null && (
                    <span>Transparency {Number(p.transparency_score).toFixed(0)}</span>
                  )}
                  {p.avg_disclosure_lag_days != null && (
                    <span>Lag {Number(p.avg_disclosure_lag_days)}d</span>
                  )}
                </div>
              </Link>
            </StaggerItem>
          ))}
        </StaggerContainer>
      </Card>
    </div>
  );
}
