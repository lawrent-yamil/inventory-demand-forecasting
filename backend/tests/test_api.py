from datetime import date, timedelta


def test_list_products_includes_stock(client, product):
    response = client.get("/products")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["sku"] == "TL-100"
    assert item["category"] == "Tools"
    assert item["stock_on_hand"] == 10


def test_search_matches_name_or_sku(client, product):
    assert client.get("/products", params={"search": "hammer"}).json()["total"] == 1
    assert client.get("/products", params={"search": "tl-100"}).json()["total"] == 1
    assert client.get("/products", params={"search": "drill"}).json()["total"] == 0


def test_create_product_and_reject_duplicate_sku(client, product):
    payload = {
        "sku": "TL-200",
        "name": "Test Saw",
        "category_id": product.category_id,
        "unit_cost": "8.00",
        "unit_price": "14.00",
    }
    created = client.post("/products", json=payload)
    assert created.status_code == 201
    assert created.json()["stock_on_hand"] == 0

    duplicate = client.post("/products", json=payload)
    assert duplicate.status_code == 409


def test_create_product_validates_input(client, product):
    response = client.post(
        "/products",
        json={"sku": "bad sku", "name": "", "category_id": 1, "unit_cost": -1, "unit_price": 1},
    )
    assert response.status_code == 422


def test_update_product_changes_only_sent_fields(client, product):
    response = client.patch(f"/products/{product.id}", json={"unit_price": "11.00"})
    assert response.status_code == 200
    body = response.json()
    assert body["unit_price"] == "11.00"
    assert body["name"] == "Test Hammer"


def test_unknown_product_returns_404(client):
    assert client.get("/products/999999").status_code == 404


def test_sale_reduces_stock_and_creates_movement(client, product):
    response = client.post("/sales", json={"product_id": product.id, "quantity": 3})
    assert response.status_code == 201
    assert response.json()["unit_price"] == "9.50"

    assert client.get(f"/products/{product.id}").json()["stock_on_hand"] == 7
    movements = client.get(f"/products/{product.id}/movements").json()
    assert movements[0]["movement_type"] == "sale"
    assert movements[0]["quantity"] == -3


def test_sale_larger_than_stock_is_rejected(client, product):
    response = client.post("/sales", json={"product_id": product.id, "quantity": 11})
    assert response.status_code == 409
    assert client.get(f"/products/{product.id}").json()["stock_on_hand"] == 10


def test_purchase_and_adjustment_change_stock(client, product):
    purchase = client.post(
        "/movements",
        json={"product_id": product.id, "movement_type": "purchase", "quantity": 5},
    )
    assert purchase.status_code == 201
    adjustment = client.post(
        "/movements",
        json={
            "product_id": product.id,
            "movement_type": "adjustment",
            "quantity": -2,
            "note": "Damaged in storage",
        },
    )
    assert adjustment.status_code == 201
    assert client.get(f"/products/{product.id}").json()["stock_on_hand"] == 13


def test_movement_rules(client, product):
    negative_purchase = {"product_id": product.id, "movement_type": "purchase", "quantity": -1}
    assert client.post("/movements", json=negative_purchase).status_code == 422

    too_large = {"product_id": product.id, "movement_type": "adjustment", "quantity": -50}
    assert client.post("/movements", json=too_large).status_code == 409

    manual_sale = {"product_id": product.id, "movement_type": "sale", "quantity": -1}
    assert client.post("/movements", json=manual_sale).status_code == 422


def test_weekly_sales_series(client, product):
    for day, qty in [(date(2026, 3, 2), 1), (date(2026, 3, 4), 2), (date(2026, 3, 10), 4)]:
        client.post(
            "/sales",
            json={"product_id": product.id, "quantity": qty, "sold_on": day.isoformat()},
        )
    response = client.get(
        f"/products/{product.id}/sales",
        params={"start": "2026-03-01", "end": "2026-03-15", "granularity": "week"},
    )
    assert response.status_code == 200
    assert response.json() == [
        {"period_start": "2026-03-02", "units": 3, "revenue": "28.50"},
        {"period_start": "2026-03-09", "units": 4, "revenue": "38.00"},
    ]


def test_summary(client, product):
    client.post("/sales", json={"product_id": product.id, "quantity": 2})
    body = client.get("/summary").json()
    assert body["products"] == 1
    assert body["units_in_stock"] == 8
    assert body["stock_value"] == "40.00"
    assert body["units_sold_last_30_days"] == 2
    assert body["revenue_last_30_days"] == "19.00"


def test_product_forecast_endpoint(client, product):
    last_week = (date.today() - timedelta(days=7)).isoformat()
    client.post("/sales", json={"product_id": product.id, "quantity": 2, "sold_on": last_week})
    response = client.get(f"/products/{product.id}/forecast", params={"horizon": 4})
    assert response.status_code == 200
    body = response.json()
    assert body["sku"] == "TL-100"
    assert body["method"] == "baseline"  # far too little history for the model
    assert len(body["forecast"]) == 4
    assert body["reorder"]["stock_on_hand"] == 8


def test_reorder_report(client, product):
    response = client.get("/reorder")
    assert response.status_code == 200
    items = response.json()
    assert [item["sku"] for item in items] == ["TL-100"]
    assert client.get("/reorder", params={"status": "bad"}).status_code == 422


def test_reorder_reflects_new_sales_and_stock(client, product):
    assert client.get("/reorder").json()[0]["stock_on_hand"] == 10
    client.post("/sales", json={"product_id": product.id, "quantity": 4})
    assert client.get("/reorder").json()[0]["stock_on_hand"] == 6
