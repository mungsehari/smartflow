# SmartFlow

Multi-tenant Integration & Workflow Automation Platform (MVP).

## Tech Stack
- **Backend:** Python FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL, Celery + Redis
- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS

## Local Setup

### 1. Start Infrastructure (PostgreSQL & Redis)
If using Docker (Colima on macOS):
```bash
colima start
docker compose up -d
```

### 2. Backend Setup
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
