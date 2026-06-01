export const CHART_COLORS = [
  "rgb(var(--dt-accent))",
  "rgb(var(--dt-positive))",
  "#f59e0b",
  "#8b5cf6",
  "rgb(var(--dt-negative))",
  "#06b6d4",
];

import type { CSSProperties } from "react";

export function chartTooltipStyle(): CSSProperties {
  return {
    background: "var(--dt-chart-tooltip-bg)",
    border: "1px solid var(--dt-chart-tooltip-border)",
    borderRadius: "6px",
    fontSize: 12,
    color: "rgb(var(--dt-text))",
  };
}

export function chartAxisTick() {
  return { fontSize: 10, fill: "rgb(var(--dt-muted))" };
}

export function chartGridStroke() {
  return "var(--dt-chart-grid)";
}
