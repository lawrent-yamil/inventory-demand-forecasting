"""Load the sample catalog and two years of simulated history into the database.

Usage:
    python -m app.seed            # loads data only if the database is empty
    python -m app.seed --reset    # deletes existing data and loads it again
"""

import argparse
from datetime import date, timedelta

from sqlalchemy import insert, select, text
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Category, InventoryMovement, Product, Sale
from app.seed.catalog import CATALOG
from app.seed.generator import simulate_catalog

HISTORY_DAYS = 730


def reset(db: Session) -> None:
    # TRUNCATE is faster than DELETE and RESTART IDENTITY makes ids start at 1 again.
    tables = ", ".join(m.__tablename__ for m in (InventoryMovement, Sale, Product, Category))
    db.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


def load(db: Session, end: date, seed: int) -> dict[str, int]:
    start = end - timedelta(days=HISTORY_DAYS - 1)

    categories = {name: Category(name=name) for name in sorted({p.category for p in CATALOG})}
    db.add_all(categories.values())
    db.flush()

    products: dict[str, Product] = {}
    for spec in CATALOG:
        products[spec.sku] = Product(
            sku=spec.sku,
            name=spec.name,
            category_id=categories[spec.category].id,
            unit_cost=spec.unit_cost,
            unit_price=spec.unit_price,
            lead_time_days=spec.lead_time_days,
        )
    db.add_all(products.values())
    db.flush()

    histories = simulate_catalog(CATALOG, start, end, seed=seed)
    sale_rows, movement_rows = [], []
    for spec in CATALOG:
        product = products[spec.sku]
        history = histories[spec.sku]
        sale_rows += [
            {"product_id": product.id, "sold_on": d, "quantity": q, "unit_price": spec.unit_price}
            for d, q in history.sales
        ]
        movement_rows += [
            {
                "product_id": product.id,
                "occurred_on": d,
                "movement_type": t,
                "quantity": q,
                "note": n,
            }
            for d, t, q, n in history.movements
        ]

    # Bulk inserts: one statement per table instead of one per row.
    db.execute(insert(Sale), sale_rows)
    db.execute(insert(InventoryMovement), movement_rows)
    return {
        "categories": len(categories),
        "products": len(products),
        "sales": len(sale_rows),
        "movements": len(movement_rows),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Load sample inventory data.")
    parser.add_argument("--reset", action="store_true", help="delete existing data first")
    parser.add_argument("--seed", type=int, default=42, help="random seed for reproducible data")
    args = parser.parse_args()

    with SessionLocal() as db, db.begin():
        if args.reset:
            reset(db)
        elif db.scalar(select(Product.id).limit(1)) is not None:
            print("Database already has data. Use --reset to load it again.")
            return
        counts = load(db, end=date.today() - timedelta(days=1), seed=args.seed)
    print("Loaded " + ", ".join(f"{v} {k}" for k, v in counts.items()))


if __name__ == "__main__":
    main()
