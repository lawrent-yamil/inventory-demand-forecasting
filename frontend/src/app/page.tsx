import { API_URL, apiGet } from "@/lib/api";

type Health = { status: string; database: string };

async function getHealth(): Promise<Health | null> {
  try {
    return await apiGet<Health>("/health");
  } catch {
    return null;
  }
}

export default async function Home() {
  const health = await getHealth();

  return (
    <main className="mx-auto max-w-3xl px-6 py-16">
      <h1 className="text-3xl font-semibold">Inventory Demand Forecasting</h1>
      <p className="mt-2 text-slate-600">
        Inventory management with sales-based demand forecasting.
      </p>

      <section className="mt-10 rounded-lg border border-slate-200 bg-white p-6">
        <h2 className="text-lg font-medium">Backend status</h2>
        <p className="mt-1 text-sm text-slate-500">{API_URL}</p>
        {health ? (
          <dl className="mt-4 grid grid-cols-2 gap-2 text-sm">
            <dt className="text-slate-500">API</dt>
            <dd>{health.status}</dd>
            <dt className="text-slate-500">Database</dt>
            <dd>{health.database}</dd>
          </dl>
        ) : (
          <p className="mt-4 text-sm text-red-600">The API is not reachable.</p>
        )}
      </section>
    </main>
  );
}
