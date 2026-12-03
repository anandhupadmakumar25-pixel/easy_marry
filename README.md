# easy_marry

Unified Python FastAPI backend for **Easy Marry** (Web, Android, and iOS).

## Railway Deployment
1. Add a **PostgreSQL** service in Railway.
2. Connect this repository and set:
   - `DATABASE_URL=${{Postgres.DATABASE_URL}}`
   - `SECRET_KEY=<long-random-secret>`
   - `ENVIRONMENT=production`
3. Health check endpoint: `GET /health`
4. API docs: `GET /docs`
