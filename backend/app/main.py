from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import categories, forecast, movements, products, sales, summary
from app.core.config import settings
from app.db import database_is_up

app = FastAPI(
    title="Inventory Demand Forecasting API",
    description="Inventory management with sales-based demand forecasting.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "database": "up" if database_is_up() else "down"}


for router in (
    categories.router,
    products.router,
    sales.router,
    movements.router,
    summary.router,
    forecast.router,
):
    app.include_router(router)
