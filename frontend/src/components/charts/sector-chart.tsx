"use client";

import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, CartesianGrid } from "recharts";
import { CHART_COLORS, chartAxisTick, chartGridStroke, chartTooltipStyle } from "./chart-theme";

export function SectorChart({
  data,
}: {
  data: { sector: string; trade_count: number }[];
}) {
  if (!data.length) {
    return <p className="py-8 text-center text-xs text-terminal-muted">No sector data</p>;
  }

  return (
    <div className="transition-all duration-300 rounded-dt hover:shadow-neon-accent">
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={data} margin={{ top: 8, right: 8, left: -8, bottom: 48 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={chartGridStroke()} vertical={false} />
          <XAxis
            dataKey="sector"
            tick={chartAxisTick()}
            angle={-28}
            textAnchor="end"
            height={56}
            interval={0}
          />
          <YAxis tick={chartAxisTick()} width={36} />
          <Tooltip contentStyle={chartTooltipStyle()} cursor={{ fill: "var(--dt-accent-muted)" }} />
          <Bar
            dataKey="trade_count"
            name="Trades"
            radius={[4, 4, 0, 0]}
            maxBarSize={44}
            animationBegin={200}
            animationDuration={700}
            animationEasing="ease-out"
          >
            {data.map((_, i) => (
              <Cell
                key={i}
                fill={CHART_COLORS[i % CHART_COLORS.length]}
                className="transition-opacity duration-200 hover:opacity-80"
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
