// Types that mirror the FastAPI response models in backend/app/schemas.py.
// Decimal fields arrive as strings to keep their exact value.

export type Status = "ok" | "reorder" | "critical";

export type Category = { id: number; name: string };

export type Product = {
  id: number;
  sku: string;
  name: string;
  category_id: number;
  category: string;
  unit_cost: string;
  unit_price: string;
  lead_time_days: number;
  stock_on_hand: number;
};

export type ProductList = { items: Product[]; total: number };

export type Summary = {
  products: number;
  units_in_stock: number;
  stock_value: string;
  units_sold_last_30_days: number;
  revenue_last_30_days: string;
};

export type ReorderAdvice = {
  stock_on_hand: number;
  avg_daily_demand: number;
  days_of_cover: number | null;
  safety_stock: number;
  reorder_point: number;
  suggested_order: number;
  status: Status;
};

export type ReorderItem = ReorderAdvice & {
  product_id: number;
  sku: string;
  name: string;
  lead_time_days: number;
};

export type ForecastWeek = {
  week_start: string;
  units: number;
  lower: number | null;
  upper: number | null;
};

export type BacktestWeek = {
  week_start: string;
  actual: number;
  predicted: number;
  baseline: number;
};

export type Backtest = {
  weeks: number;
  model_mae: number;
  baseline_mae: number;
  model_wape: number;
  baseline_wape: number;
  points: BacktestWeek[];
};

export type ProductForecast = {
  product_id: number;
  sku: string;
  name: string;
  method: string;
  history: ForecastWeek[];
  forecast: ForecastWeek[];
  backtest: Backtest | null;
  reorder: ReorderAdvice;
};

export type Movement = {
  id: number;
  product_id: number;
  movement_type: "purchase" | "sale" | "adjustment";
  quantity: number;
  occurred_on: string;
  note: string | null;
};
