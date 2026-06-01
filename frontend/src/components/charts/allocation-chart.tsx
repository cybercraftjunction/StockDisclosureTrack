"use client";

import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from "recharts";
import { CHART_COLORS, chartTooltipStyle } from "./chart-theme";

export function AllocationChart({
  data,
}: {
  data: { name: string; value: number }[];
}) {
  if (!data.length) {
    return <p className="py-8 text-center text-xs text-terminal-muted">No allocation data</p>;
  }

  return (
    <div className="transition-all duration-300 rounded-dt hover:shadow-neon-accent">
    <ResponsiveContainer width="100%" height={260}>
      <PieChart>
        <Pie
          data={data}
          dataKey="value"
          nameKey="name"
          cx="50%"
          cy="50%"
          innerRadius={48}
          outerRadius={88}
          paddingAngle={2}
        >
          {data.map((_, i) => (
            <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} stroke="transparent" />
          ))}
        </Pie>
        <Tooltip
          contentStyle={chartTooltipStyle()}
          formatter={(value: number) => [`${value}%`, "Weight"]}
        />
        <Legend
          wrapperStyle={{ fontSize: 11, color: "rgb(var(--dt-muted))" }}
          formatter={(value) => (
            <span style={{ color: "rgb(var(--dt-text-secondary))" }}>{value}</span>
          )}
        />
      </PieChart>
    </ResponsiveContainer>
    </div>
  );
}
