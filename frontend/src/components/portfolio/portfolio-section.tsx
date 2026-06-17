"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { Card } from "@/components/ui/card";
import type { InferredPositionListResponse } from "@/lib/api";

function statusColor(status: string): string {
  switch (status) {
    case "VERY_LIKELY_ACTIVE":
      return "var(--terminal-green)";
    case "LIKELY_ACTIVE":
      return "var(--terminal-green, #22c55e)";
    case "UNCERTAIN":
      return "var(--terminal-yellow)";
    case "LIKELY_EXITED":
      return "var(--terminal-orange, #d97706)";
    case "PRESUMED_EXITED":
      return "var(--terminal-red)";
    default:
      return "var(--terminal-muted)";
  }
}

function statusLabel(status: string): string {
  return status
    .replace(/_/g, " ")
    .toLowerCase()
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function confidenceColor(score: number | null): string {
  if (score == null) return "var(--terminal-muted)";
  if (score >= 80) return "var(--terminal-green)";
  if (score >= 60) return "var(--terminal-green, #22c55e)";
  if (score >= 40) return "var(--terminal-yellow)";
  return "var(--terminal-red)";
}

interface PortfolioSectionProps {
  data: InferredPositionListResponse | null;
  slug: string;
  loading?: boolean;
}

export function PortfolioSection({ data, slug, loading }: PortfolioSectionProps) {
  if (loading) {
    return (
      <div className="rounded-dt-xl border border-terminal-border bg-terminal-panel p-4">
        <div className="animate-shimmer h-3 w-32 rounded-dt bg-terminal-border/50" />
        <div className="animate-shimmer mt-4 h-[260px] rounded-dt bg-terminal-border/50" />
      </div>
    );
  }

  const positions = data?.positions ?? [];

  if (!positions.length) {
    return (
      <div className="flex flex-col items-center justify-center gap-4 py-12 text-center">
        <p className="text-sm text-terminal-muted">No position data available</p>
      </div>
    );
  }

  return (
    <Card title="Likely Active Positions" variant="glass" noPadding>
      <p className="px-4 pt-1 pb-2 text-2xs text-terminal-muted">
        Based on disclosed congressional trading activity
      </p>
      <div className="px-4">
        <div className="flex items-center justify-between text-2xs font-mono uppercase tracking-wider text-terminal-muted pb-2 border-b border-terminal-border/50">
          <span className="w-[16%]">Ticker</span>
          <span className="w-[18%]">Status</span>
          <span className="w-[12%] text-right">Conf.</span>
          <span className="w-[20%] text-right">Last Activity</span>
          <span className="w-[18%] text-right">B/S Disclosures</span>
        </div>
      </div>
      <ul className="divide-y divide-terminal-border/50 px-4 pb-4">
        {positions.map((p, i) => (
          <motion.li
            key={p.ticker}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.03, duration: 0.3 }}
          >
            <Link
              href={`/people/${slug}/positions/${p.ticker}`}
              className="flex items-center justify-between gap-1 py-2.5 text-xs transition-all duration-300 hover:pl-1 hover:bg-terminal-accent-muted/10"
            >
              <span className="w-[16%] flex items-center gap-1.5">
                <span className="dt-ticker text-xs">{p.ticker}</span>
              </span>
              <span
                className="w-[18%] font-mono text-2xs uppercase tracking-wider"
                style={{ color: statusColor(p.status) }}
              >
                {statusLabel(p.status)}
              </span>
              <span
                className="w-[12%] text-right font-mono tabular-nums"
                style={{ color: confidenceColor(p.confidence) }}
              >
                {p.confidence != null ? `${p.confidence}%` : "—"}
              </span>
              <span className="w-[20%] text-right font-mono tabular-nums text-terminal-muted">
                {p.last_activity?.slice(0, 10) ?? "—"}
              </span>
              <span className="w-[18%] text-right font-mono tabular-nums text-terminal-muted">
                {p.buy_count}/{p.sell_count}
              </span>
            </Link>
          </motion.li>
        ))}
      </ul>
    </Card>
  );
}
