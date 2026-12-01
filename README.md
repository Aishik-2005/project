# CivicPredict — Municipal Grievance SLA Breach Predictor & Proactive Escalation System

CivicPredict is a production-oriented full-stack municipal grievance intelligence platform built with **Next.js (App Router)**, **FastAPI**, **PostgreSQL + PostGIS**, **Scikit-learn**, **Celery + Redis**, **WebSockets**, and **MapLibre GL JS**.

## Architecture

- **Frontend (`frontend/`)**: Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, shadcn/ui primitives, Lucide React, Recharts, MapLibre GL JS, Vitest, Playwright.
- **Backend (`backend/`)**: Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), Alembic migrations, JWT + RBAC, WebSockets (`/ws/dashboard`).
- **ML Pipeline (`backend/app/ml/`)**:
  - **Category Classifier**: TF-IDF + Logistic Regression.
  - **Duplicate Detector**: Text normalization + TF-IDF Cosine Similarity ($\ge 80\%$) + Haversine geographic proximity ($\le 150\text{m}$) + temporal window ($\le 48\text{h}$) with human-in-the-loop linking.
  - **SLA Breach Predictor**: Calibrated Random Forest Classifier + Dynamic Priority Score ($\text{DPS} = 0.40R + 0.25S + 0.20I + 0.15A$).
- **Background Workers (`backend/app/workers/`)**: Celery Beat scheduled proactive SLA monitor (every 5 minutes) with Redis broker and alert deduplication.
- **Deployment (`docker-compose.yml`, `infrastructure/nginx/`)**: PostgreSQL 16 + PostGIS, Redis 7, FastAPI API, Celery Worker, Next.js Web, Nginx reverse proxy.

## Quick Start (Docker Compose)

```bash
cp .env.example .env
docker compose up --build -d
```

- Application UI: `http://localhost` (via Nginx) or `http://localhost:3000`
- FastAPI OpenAPI Docs: `http://localhost:8000/api/v1/docs`

## Default Seeded Accounts

- **System Administrator**: `admin@bscc.gov.in` / `CivicPredict@2026`
- **Department Officer (PHEO)**: `nodal.pheo@bscc.gov.in` / `CivicPredict@2026`
- **Ward Officer (Ward 24)**: `ward.officer@bscc.gov.in` / `CivicPredict@2026`

## Data Governance & Disclaimers

- All grievance records, SLA breach probabilities, and model evaluation metrics in the seeded dataset are **synthetic demonstration data** modeled around Bhubaneswar Municipal Corporation (BMC) ward names and municipal service categories.
- CivicPredict does **not** claim live integration with official BMC, ICOMC, Sahar Sathi, or 1929 systems.
