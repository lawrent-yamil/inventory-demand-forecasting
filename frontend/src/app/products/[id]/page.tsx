import Link from "next/link";
import { notFound } from "next/navigation";

import { ForecastChart } from "@/components/ForecastChart";
import { StatusBadge } from "@/components/StatusBadge";
import { StockForm } from "@/components/StockForm";
import { ApiError, apiGet } from "@/lib/api";
import { formatMoney, formatPercent, formatShortDate } from "@/lib/format";
import type { Movement, Product, ProductForecast } from "@/lib/types";

export const dynamic = "force-dynamic";

const movementLabels: Record<Movement["movement_type"], string> = {
  purchase: "Purchase",
  sale: "Sale",
  adjustment: "Adjustment",
};

async function load(id: string) {
  try {
    return await Promise.all([
      apiGet<Product>(`/products/${id}`),
      apiGet<ProductForecast>(`/products/${id}/forecast?horizon=8&history_weeks=52`),
      apiGet<Movement[]>(`/products/${id}/movements?limit=10`),
    ]);
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 422)) notFound();
    throw error;
  }
}

export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const [product, forecast, movements] = await load(id);
  const { reorder, backtest } = forecast;
  const nextFourWeeks = forecast.forecast.slice(0, 4).reduce((sum, w) => sum + w.units, 0);

  return (
    <div className="space-y-6">
      <div>
        <Link href="/products" className="text-sm text-slate-500 hover:underline">
          Products
        </Link>
        <div className="mt-1 flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-semibold tracking-tight">{product.name}</h1>
          <StatusBadge status={reorder.status} />
        </div>
        <p className="mt-1 text-sm text-slate-500">
          {product.sku} · {product.category} · {formatMoney(product.unit_price)} · supplier lead
          time {product.lead_time_days} days
        </p>
      </div>

      <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Metric label="In stock" value={String(reorder.stock_on_hand)} />
        <Metric label="Days of cover" value={reorder.days_of_cover?.toString() ?? "-"} />
        <Metric label="Forecast, next 4 weeks" value={`${Math.round(nextFourWeeks)} units`} />
        <Metric
          label="Suggested order"
          value={reorder.suggested_order > 0 ? `${reorder.suggested_order} units` : "None"}
        />
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="font-medium">Weekly demand and 8 week forecast</h2>
          <p className="text-xs text-slate-500">
            Model: {forecast.method === "ridge_regression" ? "Ridge regression" : "Baseline average"}
          </p>
        </div>
        <div className="mt-4">
          <ForecastChart
            history={forecast.history}
            forecast={forecast.forecast}
            backtest={backtest?.points}
          />
        </div>
        {backtest && (
          <p className="mt-3 text-xs text-slate-500">
            The shaded area marks the last {backtest.weeks} weeks. For those weeks the model was
            trained without them and asked to predict them; the orange line is what it predicted
            and the black line is what really sold.
          </p>
        )}
      </section>

      <div className="grid gap-6 lg:grid-cols-3">
        <section className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 className="font-medium">Reorder policy</h2>
          <dl className="mt-3 space-y-2 text-sm">
            <Row label="Average daily demand" value={reorder.avg_daily_demand.toFixed(2)} />
            <Row label="Safety stock" value={String(reorder.safety_stock)} />
            <Row label="Reorder point" value={String(reorder.reorder_point)} />
          </dl>
          <p className="mt-3 text-xs text-slate-500">
            Reorder point = forecast demand during the lead time + safety stock for a 95% service
            level.
          </p>
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 className="font-medium">Forecast accuracy</h2>
          {backtest ? (
            <>
              <dl className="mt-3 space-y-2 text-sm">
                <Row label="Model error (WAPE)" value={formatPercent(backtest.model_wape)} />
                <Row label="Baseline error (WAPE)" value={formatPercent(backtest.baseline_wape)} />
                <Row label="Model MAE (units/week)" value={backtest.model_mae.toFixed(1)} />
              </dl>
              <p className="mt-3 text-xs text-slate-500">
                Backtest on the last {backtest.weeks} weeks the model did not see (orange line in
                the chart). Baseline is the average of the previous four weeks.
              </p>
            </>
          ) : (
            <p className="mt-3 text-sm text-slate-500">Not enough history to backtest.</p>
          )}
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 className="font-medium">Register stock change</h2>
          <div className="mt-3">
            <StockForm productId={product.id} />
          </div>
        </section>
      </div>

      <section className="rounded-lg border border-slate-200 bg-white">
        <h2 className="border-b border-slate-200 px-5 py-4 font-medium">Recent movements</h2>
        <table className="w-full text-sm">
          <tbody className="divide-y divide-slate-100">
            {movements.map((m) => (
              <tr key={m.id}>
                <td className="px-5 py-2 text-slate-500">{formatShortDate(m.occurred_on)}</td>
                <td className="px-5 py-2">{movementLabels[m.movement_type]}</td>
                <td
                  className={`px-5 py-2 text-right tabular-nums ${m.quantity < 0 ? "text-red-700" : "text-emerald-700"}`}
                >
                  {m.quantity > 0 ? `+${m.quantity}` : m.quantity}
                </td>
                <td className="px-5 py-2 text-slate-500">{m.note ?? ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-1 text-xl font-semibold tabular-nums">{value}</p>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-4">
      <dt className="text-slate-500">{label}</dt>
      <dd className="font-medium tabular-nums">{value}</dd>
    </div>
  );
}
