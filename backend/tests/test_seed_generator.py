from datetime import date, timedelta

import numpy as np

from app.seed.catalog import CATALOG
from app.seed.generator import expected_demand, simulate_catalog, simulate_product

START = date(2024, 1, 1)
END = START + timedelta(days=729)


def test_same_seed_gives_same_history():
    first = simulate_catalog(CATALOG[:3], START, END, seed=7)
    second = simulate_catalog(CATALOG[:3], START, END, seed=7)
    assert first == second


def test_stock_never_goes_negative_and_ledger_matches_final_stock():
    for spec in CATALOG:
        history = simulate_product(spec, START, END, np.random.default_rng(1))
        running = 0
        for _, _, quantity, _ in sorted(history.movements, key=lambda m: m[0]):
            running += quantity
            assert running >= 0
        assert running == history.final_stock


def test_sales_and_sale_movements_agree():
    spec = CATALOG[0]
    history = simulate_product(spec, START, END, np.random.default_rng(3))
    sold = sum(q for _, q in history.sales)
    sale_movements = sum(-q for _, t, q, _ in history.movements if t == "sale")
    assert sold == sale_movements
    assert all(START <= d <= END for d, _ in history.sales)


def _month_average(spec, year, month):
    days = [date(year, month, d) for d in range(1, 29)]
    return sum(expected_demand(spec, d, START) for d in days) / len(days)


def test_seasonality_peaks_in_peak_month():
    for spec in CATALOG:
        peak = _month_average(spec, 2024, spec.peak_month)
        opposite_month = (spec.peak_month + 5) % 12 + 1
        assert peak > _month_average(spec, 2024, opposite_month)


def test_saturday_is_busier_than_sunday():
    spec = CATALOG[0]
    saturday = date(2024, 6, 8)
    sunday = date(2024, 6, 9)
    assert expected_demand(spec, saturday, START) > expected_demand(spec, sunday, START)
