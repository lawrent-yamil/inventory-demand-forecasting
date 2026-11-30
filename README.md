# Inventory Demand Forecasting

Inventory management system with sales-based demand forecasting. Next.js, FastAPI, PostgreSQL and Scikit-Learn.

> Work in progress. The full documentation, screenshots and live demo link will be added as the project is completed.

## Stack

| Layer    | Technology                          |
| -------- | ----------------------------------- |
| Frontend | Next.js (App Router), TypeScript, Tailwind CSS |
| Backend  | FastAPI, SQLAlchemy, Alembic        |
| Database | PostgreSQL                          |
| Forecast | Scikit-Learn (regression), pandas   |
| Tooling  | Docker Compose, pytest, Ruff, ESLint |

## Project structure

```
backend/    FastAPI application (API, database access, forecasting)
frontend/   Next.js dashboard
docker-compose.yml
```

## Data model

```mermaid
erDiagram
    categories ||--o{ products : contains
    products ||--o{ sales : "sold as"
    products ||--o{ inventory_movements : "moves through"

    categories {
        int id PK
        string name
    }
    products {
        int id PK
        string sku
        string name
        int category_id FK
        decimal unit_cost
        decimal unit_price
        int lead_time_days
    }
    sales {
        int id PK
        int product_id FK
        date sold_on
        int quantity
        decimal unit_price
    }
    inventory_movements {
        int id PK
        int product_id FK
        enum movement_type
        int quantity
        date occurred_on
        string note
    }
```

- `sales` holds units sold per product per day. It is the input for the forecast.
- `inventory_movements` is a stock ledger: purchases are positive, sales negative and adjustments either way. Current stock is the sum of a product's movements, so every change in stock has a record behind it.
- Schema changes are managed with Alembic migrations in `backend/migrations`.

## Sample data

`python -m app.seed` loads a home improvement store catalog (24 products in 5 categories) and simulates two years of daily sales up to yesterday. Daily demand follows a Poisson distribution whose mean combines:

- a base level per product,
- a growth trend,
- a yearly seasonal cycle (for example, paint peaks in the dry season and garden products at the start of the rainy season),
- a weekly pattern (busier Saturdays, slower Sundays),
- occasional promotion weeks.

Stock is simulated with a reorder point policy and supplier lead times, so the history includes purchases and occasional stockouts. The random seed is fixed, so the data is reproducible.

## Run locally

Requirements: Docker and Docker Compose.

```bash
docker compose up --build
```

- Dashboard: http://localhost:3000
- API: http://localhost:8000
- API docs (Swagger): http://localhost:8000/docs

The API applies the database migrations when it starts. Load the sample data with:

```bash
docker compose exec api python -m app.seed
```

### Without Docker

Backend (Python 3.12+), with a PostgreSQL instance running:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

Frontend (Node.js 20+):

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

## Tests

```bash
cd backend && pytest
cd frontend && npm run lint
```

## License

MIT
