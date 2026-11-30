"""Request and response models. Pydantic validates every request against these."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class ProductBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category_id: int
    unit_cost: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    unit_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    lead_time_days: int = Field(default=7, ge=0, le=365)


class ProductCreate(ProductBase):
    sku: str = Field(min_length=1, max_length=32, pattern=r"^[A-Z0-9-]+$")


class ProductUpdate(BaseModel):
    """All fields are optional: only the fields that are sent are changed."""

    name: str | None = Field(default=None, min_length=1, max_length=120)
    category_id: int | None = None
    unit_cost: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    unit_price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    lead_time_days: int | None = Field(default=None, ge=0, le=365)


class ProductRead(ProductBase):
    id: int
    sku: str
    category: str
    stock_on_hand: int


class ProductList(BaseModel):
    items: list[ProductRead]
    total: int


class SaleCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    sold_on: date | None = None  # defaults to today
    unit_price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)


class SaleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    sold_on: date
    quantity: int
    unit_price: Decimal


class SalesPoint(BaseModel):
    period_start: date
    units: int
    revenue: Decimal


class MovementCreate(BaseModel):
    """Manual stock changes. Sales create their own movements through POST /sales."""

    product_id: int
    movement_type: Literal["purchase", "adjustment"]
    quantity: int
    occurred_on: date | None = None
    note: str | None = Field(default=None, max_length=500)


class MovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    movement_type: str
    quantity: int
    occurred_on: date
    note: str | None


class Summary(BaseModel):
    products: int
    units_in_stock: int
    stock_value: Decimal
    units_sold_last_30_days: int
    revenue_last_30_days: Decimal


class ForecastWeek(BaseModel):
    week_start: date
    units: float
    lower: float | None = None
    upper: float | None = None


class BacktestWeekRead(BaseModel):
    week_start: date
    actual: float
    predicted: float
    baseline: float


class BacktestRead(BaseModel):
    weeks: int
    model_mae: float
    baseline_mae: float
    model_wape: float
    baseline_wape: float
    points: list[BacktestWeekRead]


class ReorderAdviceRead(BaseModel):
    stock_on_hand: int
    avg_daily_demand: float
    days_of_cover: float | None
    safety_stock: int
    reorder_point: int
    suggested_order: int
    status: Literal["ok", "reorder", "critical"]


class ProductForecast(BaseModel):
    product_id: int
    sku: str
    name: str
    method: str
    history: list[ForecastWeek]
    forecast: list[ForecastWeek]
    backtest: BacktestRead | None
    reorder: ReorderAdviceRead


class ReorderItem(ReorderAdviceRead):
    product_id: int
    sku: str
    name: str
    lead_time_days: int
