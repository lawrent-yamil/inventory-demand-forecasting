"""Backtest the forecasting model on every product and compare it with the naive baseline.

Usage:
    python -m app.forecast.evaluate
"""

from datetime import date

from sqlalchemy import select

from app.db import SessionLocal
from app.forecast.model import BACKTEST_WEEKS, backtest
from app.forecast.service import series_for, weekly_sales
from app.models import Product


def main() -> None:
    with SessionLocal() as db:
        weekly = weekly_sales(db, date.today())
        products = db.scalars(select(Product).order_by(Product.sku)).all()

        print(f"Backtest on the last {BACKTEST_WEEKS} complete weeks (WAPE, lower is better)\n")
        print(f"{'SKU':<8} {'Model':>7} {'Baseline':>9}")
        model_error = baseline_error = total_units = 0.0
        wins = evaluated = 0
        for product in products:
            series = series_for(weekly, product.id)
            result = backtest(series)
            if result is None:
                continue
            units = float(series.iloc[-BACKTEST_WEEKS:].sum())
            model_error += result.model_wape * units
            baseline_error += result.baseline_wape * units
            total_units += units
            evaluated += 1
            wins += result.model_wape < result.baseline_wape
            print(f"{product.sku:<8} {result.model_wape:>7.1%} {result.baseline_wape:>9.1%}")

        if total_units:
            print(
                f"\nAll products: model {model_error / total_units:.1%}, "
                f"baseline {baseline_error / total_units:.1%}. "
                f"Model is better on {wins} of {evaluated} products."
            )


if __name__ == "__main__":
    main()
