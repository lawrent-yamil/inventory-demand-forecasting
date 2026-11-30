from dataclasses import asdict
from datetime import date

from fastapi import APIRouter, Query

from app.api.deps import DbSession, get_product_or_404
from app.forecast import service
from app.schemas import ForecastWeek, ProductForecast, ReorderItem

router = APIRouter(tags=["forecast"])


@router.get("/products/{product_id}/forecast", response_model=ProductForecast)
def product_forecast(
    product_id: int,
    db: DbSession,
    horizon: int = Query(default=8, ge=1, le=26, description="Weeks to forecast"),
    history_weeks: int = Query(default=26, ge=1, le=156, description="Past weeks returned"),
):
    """Weekly demand forecast with an 80% interval, backtest metrics and reorder advice."""
    product = get_product_or_404(db, product_id)
    series, result, advice = service.product_forecast(db, product, horizon, date.today())
    history = [
        ForecastWeek(week_start=week.date(), units=units)
        for week, units in series.iloc[-history_weeks:].items()
    ]
    forecast = [
        ForecastWeek(
            week_start=p.week_start.date(),
            units=round(p.units, 1),
            lower=round(p.lower, 1),
            upper=round(p.upper, 1),
        )
        for p in result.points
    ]
    return ProductForecast(
        product_id=product.id,
        sku=product.sku,
        name=product.name,
        method=result.method,
        history=history,
        forecast=forecast,
        backtest=(
            {k: round(v, 3) for k, v in asdict(result.backtest).items()}
            if result.backtest
            else None
        ),
        reorder=asdict(advice),
    )


@router.get("/reorder", response_model=list[ReorderItem])
def reorder_report(
    db: DbSession,
    horizon: int = Query(default=8, ge=1, le=26),
    status: str | None = Query(default=None, pattern="^(ok|reorder|critical)$"),
):
    """Reorder advice for all products, most urgent first."""
    items = [
        ReorderItem(
            product_id=product.id,
            sku=product.sku,
            name=product.name,
            lead_time_days=product.lead_time_days,
            **asdict(advice),
        )
        for product, advice in service.reorder_report(db, horizon, date.today())
    ]
    return [item for item in items if status is None or item.status == status]
