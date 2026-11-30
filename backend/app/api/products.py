from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import DbSession, get_product_or_404
from app.models import Category, InventoryMovement, Product
from app.schemas import (
    MovementRead,
    ProductCreate,
    ProductList,
    ProductRead,
    ProductUpdate,
    SalesPoint,
)
from app.services import inventory

router = APIRouter(prefix="/products", tags=["products"])


def _to_read(product: Product, category: str, stock: int) -> ProductRead:
    return ProductRead(
        id=product.id,
        sku=product.sku,
        name=product.name,
        category_id=product.category_id,
        category=category,
        unit_cost=product.unit_cost,
        unit_price=product.unit_price,
        lead_time_days=product.lead_time_days,
        stock_on_hand=stock,
    )


def _read_one(db, product_id: int) -> ProductRead:
    row = db.execute(
        inventory.products_with_stock_query().where(Product.id == product_id)
    ).one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Product {product_id} not found")
    return _to_read(*row)


def _ensure_category(db, category_id: int) -> None:
    if db.get(Category, category_id) is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, f"Category {category_id} does not exist"
        )


@router.get("", response_model=ProductList)
def list_products(
    db: DbSession,
    category_id: int | None = None,
    search: str | None = Query(default=None, description="Matches SKU or name"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    query = inventory.products_with_stock_query()
    if category_id is not None:
        query = query.where(Product.category_id == category_id)
    if search:
        pattern = f"%{search}%"
        query = query.where(or_(Product.sku.ilike(pattern), Product.name.ilike(pattern)))

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.execute(query.order_by(Product.sku).limit(limit).offset(offset)).all()
    return ProductList(items=[_to_read(*row) for row in rows], total=total)


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: DbSession):
    _ensure_category(db, payload.category_id)
    product = Product(**payload.model_dump())
    db.add(product)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, f"SKU {payload.sku} already exists") from None
    return _read_one(db, product.id)


@router.get("/{product_id}", response_model=ProductRead)
def get_product(product_id: int, db: DbSession):
    return _read_one(db, product_id)


@router.patch("/{product_id}", response_model=ProductRead)
def update_product(product_id: int, payload: ProductUpdate, db: DbSession):
    product = get_product_or_404(db, product_id)
    changes = payload.model_dump(exclude_unset=True)
    if "category_id" in changes:
        _ensure_category(db, changes["category_id"])
    for field, value in changes.items():
        setattr(product, field, value)
    db.commit()
    return _read_one(db, product_id)


@router.get("/{product_id}/sales", response_model=list[SalesPoint])
def product_sales(
    product_id: int,
    db: DbSession,
    start: date | None = Query(default=None, description="Defaults to 90 days before end"),
    end: date | None = Query(default=None, description="Defaults to today"),
    granularity: Literal["day", "week"] = "day",
):
    get_product_or_404(db, product_id)
    end = end or date.today()
    start = start or end - timedelta(days=89)
    if granularity == "week":
        start -= timedelta(days=start.weekday())  # include the whole first week
    if start > end:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "start must be before end")
    rows = inventory.sales_series(db, product_id, start, end, granularity)
    return [SalesPoint(period_start=d, units=u, revenue=r) for d, u, r in rows]


@router.get("/{product_id}/movements", response_model=list[MovementRead])
def product_movements(
    product_id: int,
    db: DbSession,
    limit: int = Query(default=50, ge=1, le=500),
):
    get_product_or_404(db, product_id)
    return db.scalars(
        select(InventoryMovement)
        .where(InventoryMovement.product_id == product_id)
        .order_by(InventoryMovement.occurred_on.desc(), InventoryMovement.id.desc())
        .limit(limit)
    ).all()
