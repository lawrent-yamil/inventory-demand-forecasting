from datetime import date, timedelta
from decimal import Decimal

import numpy as np
import pandas as pd

from app.forecast.model import ForecastPoint, ForecastResult, backtest, forecast
from app.forecast.service import last_complete_week_start, reorder_advice
from app.models import Product
from app.seed.catalog import CATALOG
from app.seed.generator import simulate_product


def _weekly_series(spec, weeks=104, seed=0) -> pd.Series:
    start = date(2024, 1, 1)  # a Monday
    end = start + timedelta(weeks=weeks) - timedelta(days=1)
    history = simulate_product(spec, start, end, np.random.default_rng(seed))
    daily = pd.Series({pd.Timestamp(d): q for d, q in history.sales}, dtype=float)
    return daily.resample("W-MON", label="left", closed="left").sum()


def test_forecast_has_requested_horizon_and_valid_interval():
    series = _weekly_series(CATALOG[0])
    result = forecast(series, horizon=8)
    assert result.method == "ridge_regression"
    assert len(result.points) == 8
    assert result.points[0].week_start == series.index[-1] + pd.Timedelta(weeks=1)
    for point in result.points:
        assert 0 <= point.lower <= point.units <= point.upper


def test_interval_widens_with_horizon():
    result = forecast(_weekly_series(CATALOG[0]), horizon=6)
    widths = [p.upper - p.lower for p in result.points]
    assert widths == sorted(widths)


def test_model_beats_baseline_on_seasonal_products():
    seasonal = [spec for spec in CATALOG if spec.seasonality >= 0.4]
    model_wape = baseline_wape = 0.0
    for spec in seasonal:
        result = backtest(_weekly_series(spec))
        model_wape += result.model_wape
        baseline_wape += result.baseline_wape
    assert model_wape < baseline_wape


def test_short_history_falls_back_to_baseline():
    weeks = pd.date_range("2026-01-05", periods=6, freq="W-MON")
    series = pd.Series([10, 12, 8, 10, 11, 9], index=weeks, dtype=float)
    result = forecast(series, horizon=4)
    assert result.method == "baseline"
    assert result.backtest is None
    assert all(p.units == 9.5 for p in result.points)


def test_last_complete_week_start():
    # Monday 2026-11-30: the last complete week started Monday 2026-11-23.
    assert last_complete_week_start(date(2026, 11, 30)) == date(2026, 11, 23)
    # Sunday 2026-11-29: that week has not ended yet.
    assert last_complete_week_start(date(2026, 11, 29)) == date(2026, 11, 16)


def _result(weekly_units: float, std: float) -> ForecastResult:
    week = pd.Timestamp("2026-01-05")
    points = [ForecastPoint(week, weekly_units, weekly_units, weekly_units)] * 4
    return ForecastResult(points=points, residual_std=std, backtest=None, method="test")


def _product(lead_time_days: int) -> Product:
    return Product(
        sku="X-1",
        name="X",
        category_id=1,
        unit_cost=Decimal(1),
        unit_price=Decimal(2),
        lead_time_days=lead_time_days,
    )


def test_reorder_advice_statuses():
    product = _product(lead_time_days=14)
    result = _result(weekly_units=70, std=7)  # 10 units per day
    # reorder point = 10 * 14 + ceil(1.645 * 7 * sqrt(2)) = 140 + 17 = 157

    ok = reorder_advice(product, stock=300, result=result)
    assert ok.status == "ok"
    assert ok.reorder_point == 157
    assert ok.suggested_order == 0

    reorder = reorder_advice(product, stock=150, result=result)
    assert reorder.status == "reorder"
    # order up to = 157 + 4 weeks * 70 = 437
    assert reorder.suggested_order == 437 - 150

    critical = reorder_advice(product, stock=50, result=result)
    assert critical.status == "critical"
    assert critical.days_of_cover == 5.0


def test_reorder_advice_without_demand():
    advice = reorder_advice(_product(7), stock=0, result=_result(weekly_units=0, std=0))
    assert advice.days_of_cover is None
    assert advice.status == "reorder"
    assert advice.suggested_order == 0


def test_backtest_returns_one_point_per_held_out_week():
    series = _weekly_series(CATALOG[0])
    result = backtest(series, weeks=12)
    assert [p.week_start for p in result.points] == list(series.index[-12:])
    assert [p.actual for p in result.points] == list(series.iloc[-12:])
    assert all(p.predicted >= 0 for p in result.points)
