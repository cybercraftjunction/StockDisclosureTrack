import { Card } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";

export const dynamic = "force-dynamic";

export default function MethodologyPage() {
  return (
    <div className="dt-page">
      <PageHeader
        title="Methodology"
        description="How the Congressional Exposure Inference Engine works"
      />

      <div className="space-y-6">
        {/* Data Sources */}
        <Card title="Data Sources" delay={0.05}>
          <div className="px-4 pb-4 space-y-3 text-sm text-terminal-text">
            <p>
              The platform ingests public financial disclosure data from official government sources:
            </p>
            <ul className="list-disc list-inside space-y-1 text-terminal-muted">
              <li>
                <span className="text-terminal-accent">CapitolTrades API</span> — Aggregates congressional stock trading disclosures from both the Senate and House of Representatives
              </li>
              <li>
                <span className="text-terminal-accent">House Clerk Disclosures</span> — Official Periodic Transaction Report (PTR) filings required by the STOCK Act
              </li>
            </ul>
            <p className="text-terminal-muted">
              All data is public information. The platform does not access private or non-public data.
            </p>
          </div>
        </Card>

        {/* Core Architecture */}
        <Card title="Core Architecture" delay={0.1}>
          <div className="px-4 pb-4 space-y-4">
            <p className="text-sm text-terminal-text">
              The platform transforms raw disclosures into inferred exposure through a four-stage pipeline:
            </p>
            <div className="flex flex-col items-center gap-2 py-4">
              {[
                { label: "Disclosures", desc: "Raw trading disclosures from CapitolTrades" },
                { label: "Evidence", desc: "Evidence records linking disclosures to positions" },
                { label: "Inference", desc: "Position inference engine computes exposure" },
                { label: "Confidence", desc: "Confidence scores with full explainability" },
              ].map((step, i) => (
                <div key={step.label} className="flex flex-col items-center gap-1">
                  <div className="rounded-dt border border-terminal-accent/30 bg-terminal-accent/10 px-6 py-2 text-xs font-mono text-terminal-accent">
                    {step.label}
                  </div>
                  <p className="text-2xs text-terminal-muted">{step.desc}</p>
                  {i < 3 && (
                    <div className="text-terminal-accent text-lg">↓</div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </Card>

        {/* Evidence Types */}
        <Card title="Evidence Types" delay={0.15}>
          <div className="px-4 pb-4">
            <p className="text-sm text-terminal-text mb-4">
              Evidence records link inferred positions to their source disclosures. Each evidence type has a specific weight:
            </p>
            <div className="overflow-x-auto">
              <table className="dt-data-table w-full text-xs">
                <thead>
                  <tr>
                    <th className="py-2 pr-4">Type</th>
                    <th className="py-2 pr-4">Weight</th>
                    <th className="py-2 pr-4">Source</th>
                    <th className="py-2">Description</th>
                  </tr>
                </thead>
                <tbody className="font-mono">
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">BUY_DISCLOSURE</td>
                    <td>2.0</td>
                    <td className="text-terminal-muted">Direct filing</td>
                    <td className="font-sans">Buy transaction disclosure</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">SELL_DISCLOSURE</td>
                    <td>2.0</td>
                    <td className="text-terminal-muted">Direct filing</td>
                    <td className="font-sans">Sell transaction disclosure</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">EXCHANGE_DISCLOSURE</td>
                    <td>1.0</td>
                    <td className="text-terminal-muted">Direct filing</td>
                    <td className="font-sans">Exchange or transfer disclosure</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">REPEATED_BUYING</td>
                    <td>2.0</td>
                    <td className="text-terminal-muted">Analytics</td>
                    <td className="font-sans">Pattern of multiple buy disclosures for same ticker</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">RECENT_ACTIVITY</td>
                    <td>1.5</td>
                    <td className="text-terminal-muted">Analytics</td>
                    <td className="font-sans">Activity within recent timeframe</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">LONG_TERM_ACTIVITY</td>
                    <td>1.5</td>
                    <td className="text-terminal-muted">Analytics</td>
                    <td className="font-sans">Sustained trading pattern over time</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </Card>

        {/* Confidence Model */}
        <Card title="Confidence Model" delay={0.2}>
          <div className="px-4 pb-4 space-y-4">
            <p className="text-sm text-terminal-text">
              Confidence scores range from 0-100 and are computed from five component scores:
            </p>
            <div className="overflow-x-auto">
              <table className="dt-data-table w-full text-xs">
                <thead>
                  <tr>
                    <th className="py-2 pr-4">Component</th>
                    <th className="py-2 pr-4">Range</th>
                    <th className="py-2">Logic</th>
                  </tr>
                </thead>
                <tbody className="font-mono">
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">Recency</td>
                    <td>0 – 40</td>
                    <td className="font-sans">Days since last activity: &lt;30d=40, &lt;90d=30, &lt;180d=20, &lt;365d=10</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">Buy Frequency</td>
                    <td>0 – 30</td>
                    <td className="font-sans">Number of buys: ≥5=30, ≥3=20, ≥2=15, ≥1=10</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">Sell Pressure</td>
                    <td>-30 – 0</td>
                    <td className="font-sans">Number of sells: ≥3=-30, ≥2=-20, ≥1=-10</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">Latest Signal</td>
                    <td>-20 – 20</td>
                    <td className="font-sans">Last action: Buy=+20, Sell=-20</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td className="text-terminal-accent">Persistence</td>
                    <td>0 – 15</td>
                    <td className="font-sans">Activity span: ≥2 years=15</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div className="rounded-dt border border-terminal-border bg-terminal-panel p-3">
              <p className="text-2xs font-mono text-terminal-muted">
                <span className="text-terminal-accent">Formula:</span> confidence = max(0, min(100, recency + buy_freq + sell_pressure + latest_signal + persistence))
              </p>
            </div>
          </div>
        </Card>

        {/* Status Definitions */}
        <Card title="Status Definitions" delay={0.25}>
          <div className="px-4 pb-4">
            <p className="text-sm text-terminal-text mb-4">
              Each inferred position is assigned a status based on its confidence score and activity patterns:
            </p>
            <div className="overflow-x-auto">
              <table className="dt-data-table w-full text-xs">
                <thead>
                  <tr>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 pr-4">Threshold</th>
                    <th className="py-2">Meaning</th>
                  </tr>
                </thead>
                <tbody className="font-mono">
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td style={{ color: "var(--terminal-green)" }}>VERY_LIKELY_ACTIVE</td>
                    <td>confidence ≥ 80</td>
                    <td className="font-sans">Strong evidence of active position</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td style={{ color: "var(--terminal-green, #22c55e)" }}>LIKELY_ACTIVE</td>
                    <td>confidence ≥ 60</td>
                    <td className="font-sans">Moderate evidence of active position</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td style={{ color: "var(--terminal-yellow)" }}>UNCERTAIN</td>
                    <td>confidence ≥ 40</td>
                    <td className="font-sans">Some evidence, unclear status</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td style={{ color: "var(--terminal-orange, #d97706)" }}>LIKELY_EXITED</td>
                    <td>confidence &lt; 40, sells ≥ 2, days &gt; 180</td>
                    <td className="font-sans">Evidence suggests position closed</td>
                  </tr>
                  <tr className="transition-all duration-300 hover:bg-terminal-accent-muted/10">
                    <td style={{ color: "var(--terminal-red)" }}>PRESUMED_EXITED</td>
                    <td>confidence &lt; 40</td>
                    <td className="font-sans">Default for low-confidence positions</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </Card>

        {/* Explainability Chain */}
        <Card title="Explainability Chain" delay={0.3}>
          <div className="px-4 pb-4 space-y-4">
            <p className="text-sm text-terminal-text">
              Every inferred position can be traced back to its source disclosures through a complete chain:
            </p>
            <div className="flex flex-col items-center gap-2 py-4">
              {[
                { label: "Position", desc: "Inferred position with confidence score" },
                { label: "Evidence", desc: "Evidence records linking to disclosures" },
                { label: "Disclosure", desc: "Individual trade disclosure records" },
                { label: "Official Filing", desc: "Source URL to government filing" },
              ].map((step, i) => (
                <div key={step.label} className="flex flex-col items-center gap-1">
                  <div className="rounded-dt border border-terminal-violet/30 bg-terminal-violet/10 px-6 py-2 text-xs font-mono text-terminal-violet">
                    {step.label}
                  </div>
                  <p className="text-2xs text-terminal-muted">{step.desc}</p>
                  {i < 3 && (
                    <div className="text-terminal-violet text-lg">↓</div>
                  )}
                </div>
              ))}
            </div>
            <p className="text-2xs text-terminal-muted">
              Click on any position in the Individuals page to view its full explainability chain, including the source filing URL.
            </p>
          </div>
        </Card>

        {/* Limitations */}
        <Card title="Limitations" delay={0.35}>
          <div className="px-4 pb-4 space-y-3 text-sm text-terminal-text">
            <p>
              The Congressional Exposure Inference Engine has important limitations:
            </p>
            <ul className="list-disc list-inside space-y-1 text-terminal-muted">
              <li>
                <span className="text-terminal-red">Not portfolio reconstruction</span> — We infer likely exposure, not actual holdings
              </li>
              <li>
                <span className="text-terminal-red">Not holdings estimation</span> — We do not estimate share counts or dollar values
              </li>
              <li>
                <span className="text-terminal-red">Not allocation estimation</span> — We do not compute portfolio allocation percentages
              </li>
              <li>
                <span className="text-terminal-red">Not net worth estimation</span> — We do not estimate total wealth or net worth
              </li>
              <li>
                <span className="text-terminal-yellow">Based on public data only</span> — Only disclosures that are publicly filed are included
              </li>
              <li>
                <span className="text-terminal-yellow">Confidence is probabilistic</span> — Scores represent likelihood, not certainty
              </li>
              <li>
                <span className="text-terminal-yellow">Disclosure lag exists</span> — Trades are disclosed 0-45+ days after execution
              </li>
            </ul>
          </div>
        </Card>
      </div>
    </div>
  );
}
