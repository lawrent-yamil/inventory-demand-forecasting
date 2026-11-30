import Link from "next/link";

import { StatCard } from "@/components/StatCard";
import { StatusBadge } from "@/components/StatusBadge";
import { apiGet } from "@/lib/api";
import { formatMoney, formatNumber } from "@/lib/format";
import type { ReorderItem, Summary } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function Dashboard() {
  // Both requests run in parallel.
  const [summary, reorder] = await Promise.all([
    apiGet<Summary>("/summary"),
    apiGet<ReorderItem[]>("/reorder"),
  ]);
  const alerts = reorder.filter((item) => item.status !== "ok");
  const critical = alerts.filter((item) => item.status === "critical").length;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="mt-1 text-sm text-slate-500">
          Stock levels and reorder alerts based on the weekly demand forecast.
        </p>
      </div>

      <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Stock value (at cost)" value={formatMoney(summary.stock_value)} />
        <StatCard
          label="Units in stock"
          value={formatNumber(summary.units_in_stock)}
          hint={`${summary.products} products`}
        />
        <StatCard label="Revenue, last 30 days" value={formatMoney(summary.revenue_last_30_days)} />
        <StatCard
          label="Products to reorder"
          value={String(alerts.length)}
          hint={`${critical} critical`}
        />
      </section>

      <section className="rounded-lg border border-slate-200 bg-white">
        <div className="border-b border-slate-200 px-5 py-4">
          <h2 className="font-medium">Reorder alerts</h2>
          <p className="text-sm text-slate-500">
            Critical: stock runs out before a new order could arrive. Reorder: stock is at or below
            the reorder point.
          </p>
        </div>
        {alerts.length === 0 ? (
          <p className="px-5 py-6 text-sm text-slate-500">All products have enough stock.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-slate-500">
                <tr>
                  <th className="px-5 py-2 font-medium">Product</th>
                  <th className="px-5 py-2 font-medium">Status</th>
                  <th className="px-5 py-2 text-right font-medium">In stock</th>
                  <th className="px-5 py-2 text-right font-medium">Days of cover</th>
                  <th className="px-5 py-2 text-right font-medium">Lead time</th>
                  <th className="px-5 py-2 text-right font-medium">Reorder point</th>
                  <th className="px-5 py-2 text-right font-medium">Suggested order</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {alerts.map((item) => (
                  <tr key={item.product_id} className="hover:bg-slate-50">
                    <td className="px-5 py-3">
                      <Link href={`/products/${item.product_id}`} className="hover:underline">
                        <span className="font-medium">{item.name}</span>
                        <span className="ml-2 text-slate-400">{item.sku}</span>
                      </Link>
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge status={item.status} />
                    </td>
                    <td className="px-5 py-3 text-right tabular-nums">{item.stock_on_hand}</td>
                    <td className="px-5 py-3 text-right tabular-nums">{item.days_of_cover ?? "-"}</td>
                    <td className="px-5 py-3 text-right tabular-nums">{item.lead_time_days} d</td>
                    <td className="px-5 py-3 text-right tabular-nums">{item.reorder_point}</td>
                    <td className="px-5 py-3 text-right font-medium tabular-nums">
                      {item.suggested_order}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
