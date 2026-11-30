"""Sample catalog for a home improvement store.

Each product carries the parameters that drive its simulated demand:

- base_daily: average units sold per day at the start of the period.
- yearly_trend: relative growth per year (0.10 means +10% after one year).
- peak_month: month with the highest seasonal demand.
- seasonality: strength of the yearly cycle (0.3 means +-30% around the base).
"""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ProductSpec:
    sku: str
    name: str
    category: str
    unit_cost: Decimal
    unit_price: Decimal
    lead_time_days: int
    base_daily: float
    yearly_trend: float
    peak_month: int
    seasonality: float


def _p(sku, name, category, cost, price, lead, base, trend, peak, season) -> ProductSpec:
    return ProductSpec(
        sku, name, category, Decimal(cost), Decimal(price), lead, base, trend, peak, season
    )


CATALOG: list[ProductSpec] = [
    # Tools: steady demand with a bump before December holidays.
    _p("TL-001", "Cordless Drill 20V", "Tools", "58.00", "89.90", 14, 1.6, 0.12, 12, 0.35),
    _p("TL-002", "Claw Hammer 16 oz", "Tools", "7.50", "12.90", 10, 3.2, 0.05, 12, 0.20),
    _p("TL-003", "Screwdriver Set 12 pcs", "Tools", "9.80", "16.50", 10, 2.8, 0.08, 12, 0.30),
    _p("TL-004", "Tape Measure 8 m", "Tools", "4.20", "7.90", 7, 4.5, 0.04, 3, 0.15),
    _p("TL-005", "Adjustable Wrench 10 in", "Tools", "6.10", "10.50", 10, 2.1, 0.03, 12, 0.20),
    # Electrical: stable, slight growth.
    _p("EL-001", "LED Bulb 9W (4 pack)", "Electrical", "3.60", "6.90", 7, 9.0, 0.15, 11, 0.15),
    _p("EL-002", "Extension Cord 5 m", "Electrical", "5.40", "9.90", 7, 3.4, 0.06, 12, 0.25),
    _p("EL-003", "Wall Outlet Double", "Electrical", "1.90", "3.80", 7, 6.2, 0.05, 2, 0.10),
    _p(
        "EL-004",
        "Electrical Wire 12 AWG (100 m)",
        "Electrical",
        "38.00",
        "59.00",
        14,
        0.9,
        0.10,
        2,
        0.20,
    ),
    _p("EL-005", "Circuit Breaker 20A", "Electrical", "6.80", "11.90", 10, 1.8, 0.04, 2, 0.15),
    # Plumbing: peaks in the rainy season.
    _p("PL-001", "PVC Pipe 1/2 in (6 m)", "Plumbing", "3.10", "5.60", 7, 7.5, 0.05, 6, 0.25),
    _p("PL-002", "PVC Elbow 1/2 in", "Plumbing", "0.25", "0.60", 7, 22.0, 0.05, 6, 0.25),
    _p("PL-003", "Kitchen Faucet", "Plumbing", "24.00", "42.00", 14, 0.8, 0.08, 3, 0.20),
    _p("PL-004", "Teflon Tape", "Plumbing", "0.35", "0.90", 7, 14.0, 0.03, 6, 0.20),
    _p("PL-005", "PVC Cement 118 ml", "Plumbing", "2.20", "4.30", 7, 5.0, 0.04, 6, 0.25),
    # Paint: strong dry season peak (people paint before the rains).
    _p("PT-001", "Interior Paint White 1 gal", "Paint", "14.00", "24.90", 10, 4.0, 0.10, 2, 0.45),
    _p("PT-002", "Exterior Paint 1 gal", "Paint", "17.50", "29.90", 10, 2.6, 0.12, 2, 0.50),
    _p("PT-003", "Paint Roller 9 in", "Paint", "2.80", "5.50", 7, 5.5, 0.08, 2, 0.40),
    _p("PT-004", "Paint Brush 3 in", "Paint", "1.40", "2.90", 7, 6.5, 0.06, 2, 0.40),
    _p("PT-005", "Masking Tape 2 in", "Paint", "1.60", "3.20", 7, 7.0, 0.05, 2, 0.35),
    # Garden: peaks at the start of the rainy season.
    _p("GD-001", "Garden Hose 15 m", "Garden", "11.00", "19.90", 10, 1.9, 0.07, 1, 0.50),
    _p("GD-002", "Potting Soil 20 kg", "Garden", "4.50", "8.50", 7, 5.0, 0.09, 5, 0.45),
    _p("GD-003", "Pruning Shears", "Garden", "6.20", "11.50", 10, 1.4, 0.05, 5, 0.40),
    _p("GD-004", "Fertilizer 15-15-15 (2 kg)", "Garden", "5.10", "9.20", 10, 3.1, 0.11, 5, 0.50),
]
