"""Connects the forecasting model with the database and turns forecasts into reorder advice."""

import math
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.forecast.model import ForecastResult, forecast
from app.models import Product, Sale
from app.services.inventory import get_stock, stock_subquery

Z_95 = 1.645  # 95% service level: stock should cover demand in 95% of lead times
COVERAGE_WEEKS = 4  # an order should cover about this many weeks after it arrives


@dataclass
class ReorderAdvice:
    stock_on_hand: int
    avg_daily_demand: float
    days_of_cover: float | None
    safety_stock: int
    reorder_point: int
    suggested_order: int
    status: str  # "ok", "reorder" or "critical"


def last_complete_week_start(today: date) -> date:
    """Monday of the last week that has fully ended before today."""
    this_monday = today - timedelta(days=today.weekday())
    return this_monday - timedelta(weeks=1)


def weekly_sales(db: Session, today: date, product_ids: list[int] | None = None) -> pd.DataFrame:
    """Units sold per product and complete week, with zero for weeks without sales."""
    week = func.date_trunc("week", Sale.sold_on).cast(Sale.sold_on.type).label("week_start")
    last_week = last_complete_week_start(today)
    query = (
        select(Sale.product_id, week, func.sum(Sale.quantity).label("units"))
        .where(Sale.sold_on < last_week + timedelta(weeks=1))
        .group_by(Sale.product_id, week)
    )
    if product_ids is not None:
        query = query.where(Sale.product_id.in_(product_ids))
    df = pd.DataFrame(db.execute(query).all(), columns=["product_id", "week_start", "units"])
    if df.empty:
        return df
    df["week_start"] = pd.to_datetime(df["week_start"])
    weeks = pd.date_range(df["week_start"].min(), pd.Timestamp(last_week), freq="W-MON")
    full_index = pd.MultiIndex.from_product(
        [sorted(df["product_id"].unique()), weeks], names=["product_id", "week_start"]
    )
    return (
        df.set_index(["product_id", "week_start"]).reindex(full_index, fill_value=0).reset_index()
    )


def series_for(weekly: pd.DataFrame, product_id: int) -> pd.Series:
    if weekly.empty:
        return pd.Series(dtype=float)
    rows = weekly[weekly["product_id"] == product_id]
    return rows.set_index("week_start")["units"].astype(float)


def reorder_advice(product: Product, stock: int, result: ForecastResult) -> ReorderAdvice:
    """Reorder point policy driven by the forecast.

    reorder point = expected demand during the supplier lead time + safety stock
    safety stock  = z * weekly forecast error * sqrt(lead time in weeks)
    """
    weekly_forecast = sum(p.units for p in result.points) / max(len(result.points), 1)
    daily = weekly_forecast / 7
    lead_weeks = product.lead_time_days / 7

    safety_stock = math.ceil(Z_95 * result.residual_std * math.sqrt(lead_weeks))
    reorder_point = math.ceil(daily * product.lead_time_days) + safety_stock
    order_up_to = reorder_point + math.ceil(weekly_forecast * COVERAGE_WEEKS)
    days_of_cover = stock / daily if daily > 0 else None

    if days_of_cover is not None and days_of_cover < product.lead_time_days:
        status = "critical"  # stock runs out before a new order could arrive
    elif stock <= reorder_point:
        status = "reorder"
    else:
        status = "ok"
    suggested = max(0, order_up_to - stock) if status != "ok" else 0

    return ReorderAdvice(
        stock_on_hand=stock,
        avg_daily_demand=round(daily, 2),
        days_of_cover=round(days_of_cover, 1) if days_of_cover is not None else None,
        safety_stock=safety_stock,
        reorder_point=reorder_point,
        suggested_order=suggested,
        status=status,
    )


def product_forecast(db: Session, product: Product, horizon: int, today: date):
    weekly = weekly_sales(db, today, [product.id])
    series = series_for(weekly, product.id)
    result = forecast(series, horizon)
    advice = reorder_advice(product, get_stock(db, product.id), result)
    return series, result, advice


# Forecasts only change when sales change or a new week starts, so the forecasts for all
# products are cached by date, horizon and a fingerprint of the sales table. Stock is
# always read fresh, so purchases and adjustments show up immediately.
_forecast_cache: dict[tuple, dict[int, ForecastResult]] = {}


def _sales_fingerprint(db: Session) -> tuple[int, int]:
    count, last_id = db.execute(select(func.count(Sale.id), func.max(Sale.id))).one()
    return count, last_id or 0


def all_forecasts(db: Session, horizon: int, today: date) -> dict[int, ForecastResult]:
    key = (last_complete_week_start(today), horizon, _sales_fingerprint(db))
    if key not in _forecast_cache:
        weekly = weekly_sales(db, today)
        product_ids = db.scalars(select(Product.id)).all()
        _forecast_cache.clear()
        _forecast_cache[key] = {
            pid: forecast(series_for(weekly, pid), horizon, with_backtest=False)
            for pid in product_ids
        }
    return _forecast_cache[key]


def reorder_report(db: Session, horizon: int, today: date):
    """Reorder advice for every product, most urgent first."""
    forecasts = all_forecasts(db, horizon, today)
    stock = stock_subquery()
    rows = db.execute(
        select(Product, func.coalesce(stock.c.stock, 0)).outerjoin(
            stock, stock.c.product_id == Product.id
        )
    ).all()
    report = []
    for product, on_hand in rows:
        result = forecasts.get(product.id) or forecast(pd.Series(dtype=float), horizon)
        report.append((product, reorder_advice(product, int(on_hand), result)))

    urgency = {"critical": 0, "reorder": 1, "ok": 2}
    report.sort(
        key=lambda item: (
            urgency[item[1].status],
            item[1].days_of_cover if item[1].days_of_cover is not None else math.inf,
        )
    )
    return report
