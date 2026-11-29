# Inventory Demand Forecasting

Inventory management system with sales-based demand forecasting. Next.js, FastAPI, PostgreSQL and Scikit-Learn.

> Work in progress. The full documentation, screenshots and live demo link will be added as the project is completed.

## Stack

| Layer    | Technology                          |
| -------- | ----------------------------------- |
| Frontend | Next.js (App Router), TypeScript, Tailwind CSS |
| Backend  | FastAPI, SQLAlchemy                 |
| Database | PostgreSQL                          |
| Forecast | Scikit-Learn (regression), pandas   |
| Tooling  | Docker Compose, pytest, Ruff, ESLint |

## Project structure

```
backend/    FastAPI application (API, database access, forecasting)
frontend/   Next.js dashboard
docker-compose.yml
```

## Run locally

Requirements: Docker and Docker Compose.

```bash
docker compose up --build
```

- Dashboard: http://localhost:3000
- API: http://localhost:8000
- API docs (Swagger): http://localhost:8000/docs

### Without Docker

Backend (Python 3.12+), with a PostgreSQL instance running:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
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
