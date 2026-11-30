from dataclasses import asdict
from datetime import date

from fastapi import APIRouter, Query

from app.api.deps import DbSession, get_product_or_404
from app.forecast import service
from app.forecast.model import Backtest
from app.schemas import BacktestRead, BacktestWeekRead, ForecastWeek, ProductForecast, ReorderItem

router = APIRouter(tags=["forecast"])


def _backtest(backtest: Backtest) -> BacktestRead:
    return BacktestRead(
        weeks=backtest.weeks,
        model_mae=round(backtest.model_mae, 3),
        baseline_mae=round(backtest.baseline_mae, 3),
        model_wape=round(backtest.model_wape, 3),
        baseline_wape=round(backtest.baseline_wape, 3),
        points=[
            BacktestWeekRead(
                week_start=p.week_start.date(),
                actual=p.actual,
                predicted=round(p.predicted, 1),
                baseline=round(p.baseline, 1),
            )
            for p in backtest.points
        ],
    )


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
        backtest=_backtest(result.backtest) if result.backtest else None,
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
