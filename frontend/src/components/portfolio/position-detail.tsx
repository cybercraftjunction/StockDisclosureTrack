"use client";

import { motion } from "framer-motion";
import type { InferredPositionDetail } from "@/lib/api";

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

function evidenceIcon(type: string): string {
  switch (type) {
    case "BUY_DISCLOSURE":
      return "+";
    case "SELL_DISCLOSURE":
      return "-";
    case "RECENT_ACTIVITY":
      return "~";
    case "REPEATED_BUYING":
      return "x";
    case "LONG_TERM_ACTIVITY":
      return "L";
    default:
      return "?";
  }
}

interface PositionDetailProps {
  position: InferredPositionDetail;
}

export function PositionDetail({ position }: PositionDetailProps) {
  const why = position.explanation;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-dt-xl border border-terminal-border bg-terminal-panel p-6"
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-6">
        <div>
          <h3 className="text-lg font-bold text-terminal-text">
            {position.ticker}{" "}
            <span className="text-sm font-normal text-terminal-muted">
              {position.company_name}
            </span>
          </h3>
          <div className="flex items-center gap-3 mt-2">
            <span
              className="px-2 py-0.5 rounded-dt text-2xs font-mono uppercase tracking-wider"
              style={{
                color: statusColor(position.status),
                backgroundColor: `${statusColor(position.status)}15`,
              }}
            >
              {position.status.replace(/_/g, " ")}
            </span>
            <span className="text-2xs text-terminal-muted">
              Confidence: {position.confidence}%
            </span>
          </div>
        </div>
        <div className="text-right text-2xs text-terminal-muted">
          <div>
            {position.buy_count} buys / {position.sell_count} sells
          </div>
          <div className="mt-1">
            {position.supporting_disclosures} disclosures
          </div>
        </div>
      </div>

      {/* Explanation */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <div className="rounded-dt border border-terminal-border/50 p-3">
          <h4 className="text-2xs font-mono uppercase tracking-wider text-terminal-green mb-2">
            Why We Think This Position Is Active
          </h4>
          {why.why_active.length > 0 ? (
            <ul className="space-y-1">
              {why.why_active.map((item, i) => (
                <li key={i} className="text-xs text-terminal-text flex items-start gap-2">
                  <span className="text-terminal-green mt-0.5">✓</span>
                  {item}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-terminal-muted">No positive signals</p>
          )}
        </div>
        <div className="rounded-dt border border-terminal-border/50 p-3">
          <h4 className="text-2xs font-mono uppercase tracking-wider text-terminal-red mb-2">
            Risk Factors
          </h4>
          {why.why_not.length > 0 ? (
            <ul className="space-y-1">
              {why.why_not.map((item, i) => (
                <li key={i} className="text-xs text-terminal-text flex items-start gap-2">
                  <span className="text-terminal-red mt-0.5">✗</span>
                  {item}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-terminal-muted">No risk factors</p>
          )}
        </div>
      </div>

      {/* Evidence Timeline */}
      <div>
        <h4 className="text-2xs font-mono uppercase tracking-wider text-terminal-muted mb-3">
          Supporting Evidence
        </h4>
        <div className="space-y-2">
          {position.evidence.map((e, i) => (
            <div
              key={i}
              className="flex items-center gap-3 text-xs py-1 border-b border-terminal-border/30 last:border-0"
            >
              <span
                className="w-5 h-5 rounded-full flex items-center justify-center text-2xs font-mono font-bold"
                style={{
                  color:
                    e.evidence_weight > 0
                      ? "var(--terminal-green)"
                      : "var(--terminal-red)",
                  backgroundColor:
                    e.evidence_weight > 0
                      ? "rgba(34,197,94,0.1)"
                      : "rgba(239,68,68,0.1)",
                }}
              >
                {evidenceIcon(e.evidence_type)}
              </span>
              <span className="flex-1 text-terminal-text">
                {e.evidence_type.replace(/_/g, " ").toLowerCase()}
              </span>
              <span className="text-terminal-muted font-mono">
                {e.evidence_date}
              </span>
              <span
                className="font-mono"
                style={{
                  color:
                    e.evidence_weight > 0
                      ? "var(--terminal-green)"
                      : e.evidence_weight < 0
                        ? "var(--terminal-red)"
                        : "var(--terminal-muted)",
                }}
              >
                {e.evidence_weight > 0 ? "+" : ""}
                {e.evidence_weight}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Score Breakdown */}
      <div className="mt-4 pt-4 border-t border-terminal-border/50">
        <h4 className="text-2xs font-mono uppercase tracking-wider text-terminal-muted mb-2">
          Score Breakdown (Algorithm v{position.algorithm_version})
        </h4>
        <div className="grid grid-cols-5 gap-2 text-center">
          <ScoreBox label="Recency" value={position.recency_score} max={40} />
          <ScoreBox
            label="Buy Freq"
            value={position.buy_frequency_score}
            max={30}
          />
          <ScoreBox
            label="Sell Act"
            value={position.sell_activity_score}
            max={-30}
          />
          <ScoreBox
            label="Latest"
            value={position.latest_signal_score}
            max={20}
          />
          <ScoreBox
            label="Persist"
            value={position.persistence_score}
            max={15}
          />
        </div>
      </div>
    </motion.div>
  );
}

function ScoreBox({
  label,
  value,
  max,
}: {
  label: string;
  value: number | null;
  max: number;
}) {
  const color =
    value == null
      ? "var(--terminal-muted)"
      : value > 0
        ? "var(--terminal-green)"
        : value < 0
          ? "var(--terminal-red)"
          : "var(--terminal-muted)";

  return (
    <div className="rounded-dt border border-terminal-border/30 p-2">
      <div className="text-2xs text-terminal-muted mb-1">{label}</div>
      <div className="text-sm font-mono font-bold" style={{ color }}>
        {value != null ? (value > 0 ? `+${value}` : value) : "—"}
      </div>
    </div>
  );
}
