"""Business rules for stock and sales, kept apart from the HTTP layer so they are easy to test."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models import Category, InventoryMovement, MovementType, Product, Sale


class InsufficientStockError(Exception):
    def __init__(self, available: int, requested: int):
        super().__init__(f"Not enough stock: {available} available, {requested} requested")
        self.available = available
        self.requested = requested


def stock_subquery():
    """Current stock per product: the sum of its ledger movements."""
    return (
        select(
            InventoryMovement.product_id,
            func.coalesce(func.sum(InventoryMovement.quantity), 0).label("stock"),
        )
        .group_by(InventoryMovement.product_id)
        .subquery()
    )


def products_with_stock_query() -> Select:
    stock = stock_subquery()
    return (
        select(Product, Category.name, func.coalesce(stock.c.stock, 0))
        .join(Category, Product.category_id == Category.id)
        .outerjoin(stock, stock.c.product_id == Product.id)
    )


def get_stock(db: Session, product_id: int, for_update: bool = False) -> int:
    if for_update:
        # Lock the product row so two concurrent sales cannot both pass the stock check.
        db.execute(select(Product.id).where(Product.id == product_id).with_for_update())
    return db.scalar(
        select(func.coalesce(func.sum(InventoryMovement.quantity), 0)).where(
            InventoryMovement.product_id == product_id
        )
    )


def record_sale(
    db: Session, product: Product, quantity: int, sold_on: date, unit_price: Decimal | None
) -> Sale:
    available = get_stock(db, product.id, for_update=True)
    if quantity > available:
        raise InsufficientStockError(available, quantity)

    sale = Sale(
        product_id=product.id,
        sold_on=sold_on,
        quantity=quantity,
        unit_price=unit_price if unit_price is not None else product.unit_price,
    )
    movement = InventoryMovement(
        product_id=product.id,
        movement_type=MovementType.SALE,
        quantity=-quantity,
        occurred_on=sold_on,
    )
    db.add_all([sale, movement])
    db.flush()
    return sale


def record_movement(
    db: Session,
    product: Product,
    movement_type: MovementType,
    quantity: int,
    occurred_on: date,
    note: str | None,
) -> InventoryMovement:
    if movement_type == MovementType.PURCHASE and quantity <= 0:
        raise ValueError("A purchase must have a positive quantity")
    if quantity == 0:
        raise ValueError("Quantity cannot be zero")

    available = get_stock(db, product.id, for_update=True)
    if available + quantity < 0:
        raise InsufficientStockError(available, -quantity)

    movement = InventoryMovement(
        product_id=product.id,
        movement_type=movement_type,
        quantity=quantity,
        occurred_on=occurred_on,
        note=note,
    )
    db.add(movement)
    db.flush()
    return movement


def sales_series(
    db: Session, product_id: int, start: date, end: date, granularity: str
) -> list[tuple[date, int, Decimal]]:
    """Units and revenue per day or per week (weeks start on Monday)."""
    period = func.date_trunc(granularity, Sale.sold_on).cast(Sale.sold_on.type)
    rows = db.execute(
        select(
            period.label("period_start"),
            func.sum(Sale.quantity),
            func.sum(Sale.quantity * Sale.unit_price),
        )
        .where(Sale.product_id == product_id, Sale.sold_on.between(start, end))
        .group_by("period_start")
        .order_by("period_start")
    ).all()
    return [(r[0], int(r[1]), r[2]) for r in rows]


def summary(db: Session, today: date) -> dict:
    stock = stock_subquery()
    products, units, value = db.execute(
        select(
            func.count(Product.id),
            func.coalesce(func.sum(stock.c.stock), 0),
            func.coalesce(func.sum(stock.c.stock * Product.unit_cost), 0),
        ).outerjoin(stock, stock.c.product_id == Product.id)
    ).one()
    since = today - timedelta(days=30)
    sold, revenue = db.execute(
        select(
            func.coalesce(func.sum(Sale.quantity), 0),
            func.coalesce(func.sum(Sale.quantity * Sale.unit_price), 0),
        ).where(Sale.sold_on > since, Sale.sold_on <= today)
    ).one()
    return {
        "products": products,
        "units_in_stock": int(units),
        "stock_value": Decimal(value).quantize(Decimal("0.01")),
        "units_sold_last_30_days": int(sold),
        "revenue_last_30_days": Decimal(revenue).quantize(Decimal("0.01")),
    }
