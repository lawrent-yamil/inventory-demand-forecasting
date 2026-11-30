"use client";

import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { formatShortDate } from "@/lib/format";
import type { ForecastWeek } from "@/lib/types";

type Point = {
  week: string;
  actual?: number;
  forecast?: number;
  range?: [number, number];
};

export function ForecastChart({
  history,
  forecast,
}: {
  history: ForecastWeek[];
  forecast: ForecastWeek[];
}) {
  const data: Point[] = history.map((w) => ({ week: w.week_start, actual: w.units }));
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
        <CartesianGrid stroke="#e2e8f0" vertical={false} />
        <XAxis
          dataKey="week"
          tickFormatter={formatShortDate}
          tick={{ fontSize: 12, fill: "#64748b" }}
          minTickGap={24}
        />
        <YAxis tick={{ fontSize: 12, fill: "#64748b" }} allowDecimals={false} />
        <Tooltip
          labelFormatter={(label) => `Week of ${formatShortDate(String(label))}`}
          formatter={(value, name) =>
            Array.isArray(value)
              ? [`${value[0]} to ${value[1]}`, name]
              : [typeof value === "number" ? value.toFixed(1) : value, name]
          }
        />
        <Legend wrapperStyle={{ fontSize: 12 }} />
        {last && <ReferenceLine x={last.week_start} stroke="#94a3b8" strokeDasharray="3 3" />}
        <Area
          dataKey="range"
          name="80% range"
          stroke="none"
          fill="#6366f1"
          fillOpacity={0.15}
          isAnimationActive={false}
        />
        <Line
          dataKey="actual"
          name="Units sold"
          stroke="#0f172a"
          strokeWidth={2}
          dot={false}
          isAnimationActive={false}
        />
        <Line
          dataKey="forecast"
          name="Forecast"
          stroke="#6366f1"
          strokeWidth={2}
          strokeDasharray="6 4"
          dot={false}
          isAnimationActive={false}
        />
      </ComposedChart>
    </ResponsiveContainer>
  );
}
