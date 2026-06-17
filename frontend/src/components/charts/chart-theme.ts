export const CHART_COLORS = [
  "rgb(var(--dt-accent))",
  "rgb(var(--dt-positive))",
  "#f59e0b",
  "#8b5cf6",
  "rgb(var(--dt-negative))",
  "#06b6d4",
  "rgb(var(--dt-neon-cyan))",
  "rgb(var(--dt-neon-magenta))",
  "rgb(var(--dt-neon-violet))",
];

import type { CSSProperties } from "react";

export function chartTooltipStyle(): CSSProperties {
  return {
    background: "var(--dt-chart-tooltip-bg)",
    border: "1px solid var(--dt-chart-tooltip-border)",
    borderRadius: "8px",
    fontSize: 12,
    color: "rgb(var(--dt-text))",
    boxShadow: "var(--dt-glow-accent)",
  };
}

export function chartAxisTick() {
  return { fontSize: 10, fill: "rgb(var(--dt-muted))" };
}

export function chartGridStroke() {
  return "var(--dt-chart-grid)";
}
