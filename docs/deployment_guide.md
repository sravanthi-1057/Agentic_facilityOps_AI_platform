# Enterprise Deployment & Operations Guide

## Agentic FacilityOps AI Platform (Milestones 1–4)

---

### 1. Local Development Setup

#### Prerequisites
- Python 3.11+
- Node.js 20+
- Optional for local production parity: MySQL 8.0+ and MongoDB 7.0+ (development mode automatically falls back to SQLite and JSON DocStore if offline).

#### Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

### 2. Production Configuration & Security Safeguards

1. Copy `.env.production.example` to `.env`:
   ```bash
   cp .env.production.example .env
   ```
2. Set `ENV=production` and configure strong credentials for `MYSQL_USER`, `MYSQL_PASSWORD`, `MONGODB_URI`, and `CORS_ORIGINS`.
3. **Production Safeguard**: When `ENV=production`, `mysql.py` and `mongodb.py` strictly disable silent fallbacks to SQLite/DocStore and raise a `RuntimeError` if either database is unreachable.

---

### 3. Database Setup (MySQL & MongoDB)

- **MySQL**: Ensure MySQL is running and the configured user has `CREATE` / `ALL PRIVILEGES` on `facilityops`. The backend automatically executes `CREATE DATABASE IF NOT EXISTS facilityops` and creates all Milestone 1–4 tables via `Base.metadata.create_all()`.
- **MongoDB**: Ensure `mongod` is listening on `27017` (or update `MONGODB_URI`).

---

### 4. Docker Compose Deployment

Build and start the complete 4-service stack (`mysql`, `mongodb`, `backend`, `frontend` with Nginx reverse proxy):

```bash
# Start all services in detached mode
docker compose up --build -d

# View service status & healthchecks
docker compose ps

# Follow backend logs
docker compose logs -f backend

# Stop services (preserves volumes)
docker compose down
```

---

### 5. Health Verification

Verify active database engines, environment mode, and API readiness:
```bash
curl -s http://localhost:8000/api/health | python3 -m json.tool
```
Confirm:
- `"status": "HEALTHY"`
- `"sql_database": { "engine": "MySQL", "fallback_active": false }`
- `"document_database": { "engine": "MongoDB", "fallback_active": false }`

---

### 6. Troubleshooting

- **MySQL `Access denied`**: Verify `MYSQL_USER` and `MYSQL_PASSWORD` in `.env` match your MySQL instance.
- **MongoDB `Connection refused`**: Confirm `mongod` or the `facilityops-mongodb` container is running on port `27017`.
- **Docker `backend` waiting on MySQL**: MySQL 8.0 takes 15–30 seconds on first initialization; `depends_on` healthcheck handles this automatically.
