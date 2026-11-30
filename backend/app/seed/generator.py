"""Synthetic sales and stock history.

Demand for each product and day is drawn from a Poisson distribution whose mean
combines four effects that are common in retail data:

1. A base level per product.
2. A linear trend (growth over time).
3. A yearly seasonal cycle that peaks in the product's peak month.
4. A weekly pattern (busier on Saturdays, slower on Sundays) and occasional
   promotion weeks with higher demand.

Stock is simulated at the same time with a reorder point policy: when stock on
hand plus open orders falls to the reorder point, a purchase order is placed and
arrives after the product's lead time. If there is not enough stock, the sale is
capped at what is available (a stockout), which is what happens in a real store.
"""

import math
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np

from app.seed.catalog import ProductSpec

# Monday=0 ... Sunday=6
WEEKDAY_FACTOR = (0.90, 0.92, 0.95, 1.00, 1.10, 1.35, 0.78)
PROMO_PROBABILITY_PER_WEEK = 0.04
PROMO_LIFT = 1.4
COVERAGE_DAYS = 30  # each purchase order covers about this many days of demand
SAFETY_DAYS = 5


@dataclass
class ProductHistory:
    sku: str
    sales: list[tuple[date, int]] = field(default_factory=list)
    # (date, movement_type, signed quantity, note)
    movements: list[tuple[date, str, int, str | None]] = field(default_factory=list)
    final_stock: int = 0


def expected_demand(spec: ProductSpec, day: date, start: date) -> float:
    """Mean daily demand before randomness (no promotions)."""
    years = (day - start).days / 365.25
    trend = 1 + spec.yearly_trend * years
    # Cosine cycle equal to 1 + seasonality in the peak month and 1 - seasonality six months later.
    month_position = (day.month - 1) + (day.day - 1) / 30.0
    seasonal = 1 + spec.seasonality * math.cos(
        2 * math.pi * (month_position - (spec.peak_month - 1)) / 12
    )
    return spec.base_daily * trend * seasonal * WEEKDAY_FACTOR[day.weekday()]


def simulate_product(
    spec: ProductSpec, start: date, end: date, rng: np.random.Generator
) -> ProductHistory:
    history = ProductHistory(sku=spec.sku)
    avg_daily = spec.base_daily
    order_qty = max(1, round(avg_daily * COVERAGE_DAYS))
    reorder_point = max(1, round(avg_daily * (spec.lead_time_days + SAFETY_DAYS)))

    stock = order_qty
    history.movements.append((start, "purchase", stock, "Opening stock"))
    pending: dict[date, int] = {}

    promo_weeks: set[int] = set()
    total_weeks = (end - start).days // 7 + 1
    for week in range(total_weeks):
        if rng.random() < PROMO_PROBABILITY_PER_WEEK:
            promo_weeks.add(week)

    day = start
    while day <= end:
        # Receive purchase orders that arrive today.
        if day in pending:
            received = pending.pop(day)
            stock += received
            history.movements.append((day, "purchase", received, "Supplier delivery"))

        mean = expected_demand(spec, day, start)
        if ((day - start).days // 7) in promo_weeks:
            mean *= PROMO_LIFT
        demand = int(rng.poisson(mean))
        sold = min(demand, stock)
        if sold > 0:
            stock -= sold
            history.sales.append((day, sold))
            history.movements.append((day, "sale", -sold, None))

        # Reorder point policy. The demand estimate follows the recent level,
        # so orders grow with the trend.
        avg_daily = 0.9 * avg_daily + 0.1 * demand
        order_qty = max(1, round(avg_daily * COVERAGE_DAYS))
        reorder_point = max(1, round(avg_daily * (spec.lead_time_days + SAFETY_DAYS)))
        on_order = sum(pending.values())
        if stock + on_order <= reorder_point:
            arrival = day + timedelta(days=spec.lead_time_days)
            pending[arrival] = pending.get(arrival, 0) + order_qty

        day += timedelta(days=1)

    history.final_stock = stock
    return history


def simulate_catalog(
    catalog: list[ProductSpec], start: date, end: date, seed: int = 42
) -> dict[str, ProductHistory]:
    rng = np.random.default_rng(seed)
    return {spec.sku: simulate_product(spec, start, end, rng) for spec in catalog}
