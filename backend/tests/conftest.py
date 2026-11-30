"""Test fixtures.

Tests that need a database use a separate PostgreSQL database (TEST_DATABASE_URL).
Each test runs inside a transaction that is rolled back at the end, so tests do not
affect each other and leave no data behind. Commits made by the API become savepoints.
"""

import os
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app import models  # noqa: F401  (registers the models)
from app.db import Base, get_db
from app.main import app
from app.models import Category, InventoryMovement, MovementType, Product

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://inventory:inventory@localhost:5432/inventory_test",
)


def _create_database_if_missing(url: str) -> None:
    target = make_url(url)
    admin = create_engine(target.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": target.database}
        )
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{target.database}"'))
    admin.dispose()


@pytest.fixture(scope="session")
def engine():
    try:
        _create_database_if_missing(TEST_DATABASE_URL)
    except OperationalError:
        pytest.skip("PostgreSQL is not available for database tests")
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(engine):
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def product(db) -> Product:
    """A product with 10 units in stock."""
    category = Category(name="Tools")
    db.add(category)
    db.flush()
    product = Product(
        sku="TL-100",
        name="Test Hammer",
        category_id=category.id,
        unit_cost=Decimal("5.00"),
        unit_price=Decimal("9.50"),
        lead_time_days=7,
    )
    db.add(product)
    db.flush()
    db.add(
        InventoryMovement(
            product_id=product.id,
            movement_type=MovementType.PURCHASE,
            quantity=10,
            occurred_on=date(2026, 1, 1),
        )
    )
    # With create_savepoint this only releases a savepoint; the outer transaction
    # is still rolled back after the test. It keeps the data if the API rolls back.
    db.commit()
    return product
