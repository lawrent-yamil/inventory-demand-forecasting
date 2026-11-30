"use client";

import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { useTheme } from "@/components/ThemeToggle";
import { formatShortDate } from "@/lib/format";
import type { BacktestWeek, ForecastWeek } from "@/lib/types";

type Point = {
  week: string;
  actual?: number;
  backtest?: number;
  forecast?: number;
  range?: [number, number];
};

export function ForecastChart({
  history,
  forecast,
  backtest = [],
}: {
  history: ForecastWeek[];
  forecast: ForecastWeek[];
  backtest?: BacktestWeek[];
}) {
  // What the model predicted for the held-out weeks, drawn over what really sold.
  const predicted = new Map(backtest.map((w) => [w.week_start, w.predicted]));
  const data: Point[] = history.map((w) => ({
    week: w.week_start,
    actual: w.units,
    backtest: predicted.get(w.week_start),
  }));
  const backtestStart = backtest[0]?.week_start;

  const dark = useTheme() === "dark";
  const colors = dark
    ? { grid: "#1e293b", axis: "#94a3b8", actual: "#e2e8f0", forecast: "#818cf8", backtest: "#fbbf24", ref: "#475569", tooltip: "#0f172a", tooltipBorder: "#334155" }
    : { grid: "#e2e8f0", axis: "#64748b", actual: "#0f172a", forecast: "#6366f1", backtest: "#d97706", ref: "#94a3b8", tooltip: "#ffffff", tooltipBorder: "#e2e8f0" };
  // Start the forecast line at the last actual week so both lines connect.
  const last = history.at(-1);
  if (last) {
    data[data.length - 1] = {
      ...data[data.length - 1],
      forecast: last.units,
      range: [last.units, last.units],
    };
  }
  for (const w of forecast) {
    data.push({ week: w.week_start, forecast: w.units, range: [w.lower ?? w.units, w.upper ?? w.units] });
  }

  return (
    <ResponsiveContainer width="100%" height={320}>
      <ComposedChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -8 }}>
        <CartesianGrid stroke={colors.grid} vertical={false} />
        <XAxis
          dataKey="week"
          tickFormatter={formatShortDate}
          tick={{ fontSize: 12, fill: colors.axis }}
          minTickGap={24}
        />
        <YAxis tick={{ fontSize: 12, fill: colors.axis }} allowDecimals={false} />
        <Tooltip
          contentStyle={{ background: colors.tooltip, borderColor: colors.tooltipBorder, borderRadius: 6 }}
          labelStyle={{ color: colors.axis }}
          labelFormatter={(label) => `Week of ${formatShortDate(String(label))}`}
          formatter={(value, name) =>
            Array.isArray(value)
              ? [`${value[0]} to ${value[1]}`, name]
              : [typeof value === "number" ? value.toFixed(1) : value, name]
          }
        />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        {backtestStart && (
          <ReferenceArea x1={backtestStart} x2={last?.week_start} fill={colors.backtest} fillOpacity={dark ? 0.06 : 0.07} />
        )}
        {last && <ReferenceLine x={last.week_start} stroke={colors.ref} strokeDasharray="3 3" />}
        <Area
          dataKey="range"
          name="80% range"
          stroke="none"
          fill={colors.forecast}
          fillOpacity={dark ? 0.2 : 0.15}
          isAnimationActive={false}
        />
        <Line
          dataKey="actual"
          name="Units sold"
          stroke={colors.actual}
          strokeWidth={2}
          dot={false}
          isAnimationActive={false}
        />
        <Line
          dataKey="backtest"
          name="Backtest prediction"
          stroke={colors.backtest}
          strokeWidth={2}
          strokeDasharray="2 3"
          dot={{ r: 2 }}
          isAnimationActive={false}
        />
        <Line
          dataKey="forecast"
          name="Forecast"
          stroke={colors.forecast}
          strokeWidth={2}
          strokeDasharray="6 4"
          dot={false}
          isAnimationActive={false}
        />
      </ComposedChart>
    </ResponsiveContainer>
  );
}
