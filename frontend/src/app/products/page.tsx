import Link from "next/link";

import { StatusBadge } from "@/components/StatusBadge";
import { apiGet } from "@/lib/api";
import { formatMoney } from "@/lib/format";
import type { Category, ProductList, ReorderItem } from "@/lib/types";

export const dynamic = "force-dynamic";

type SearchParams = Promise<{ search?: string; category_id?: string }>;

export default async function ProductsPage({ searchParams }: { searchParams: SearchParams }) {
  const { search = "", category_id = "" } = await searchParams;
  const query = new URLSearchParams({ limit: "200" });
  if (search) query.set("search", search);
  if (category_id) query.set("category_id", category_id);

  const [products, categories, reorder] = await Promise.all([
    apiGet<ProductList>(`/products?${query}`),
    apiGet<Category[]>("/categories"),
    apiGet<ReorderItem[]>("/reorder"),
  ]);
  const statusById = new Map(reorder.map((item) => [item.product_id, item]));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Products</h1>
        <p className="mt-1 text-sm text-slate-500">{products.total} products</p>
      </div>

      {/* A plain GET form: filters live in the URL, so they can be shared and work without JavaScript. */}
      <form className="flex flex-wrap gap-3">
        <input
          name="search"
          defaultValue={search}
          placeholder="Search by name or SKU"
          className="w-64 rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
        />
        <select
          name="category_id"
          defaultValue={category_id}
          className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <button className="rounded-md bg-slate-900 px-4 py-2 text-sm text-white hover:bg-slate-700">
          Filter
        </button>
        {(search || category_id) && (
          <Link href="/products" className="self-center text-sm text-slate-500 hover:underline">
            Clear
          </Link>
        )}
      </form>

      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-left text-slate-500">
            <tr>
              <th className="px-5 py-2 font-medium">SKU</th>
              <th className="px-5 py-2 font-medium">Name</th>
              <th className="px-5 py-2 font-medium">Category</th>
              <th className="px-5 py-2 text-right font-medium">Price</th>
              <th className="px-5 py-2 text-right font-medium">In stock</th>
              <th className="px-5 py-2 text-right font-medium">Days of cover</th>
              <th className="px-5 py-2 font-medium">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {products.items.map((p) => {
              const advice = statusById.get(p.id);
              return (
                <tr key={p.id} className="hover:bg-slate-50">
                  <td className="px-5 py-3 text-slate-500">{p.sku}</td>
                  <td className="px-5 py-3">
                    <Link href={`/products/${p.id}`} className="font-medium hover:underline">
                      {p.name}
                    </Link>
                  </td>
                  <td className="px-5 py-3 text-slate-600">{p.category}</td>
                  <td className="px-5 py-3 text-right tabular-nums">{formatMoney(p.unit_price)}</td>
                  <td className="px-5 py-3 text-right tabular-nums">{p.stock_on_hand}</td>
                  <td className="px-5 py-3 text-right tabular-nums">
                    {advice?.days_of_cover ?? "-"}
                  </td>
                  <td className="px-5 py-3">{advice && <StatusBadge status={advice.status} />}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {products.items.length === 0 && (
          <p className="px-5 py-6 text-sm text-slate-500">No products match the filters.</p>
        )}
      </div>
    </div>
  );
}
