# CivicPredict (TX-MGT-03) — Full-Stack Application Architecture Specification

**Project:** Municipal Grievance SLA Breach Predictor and Proactive Escalation System  
**Organization:** Bhubaneswar Smart City Corporation (BSCC)  
**Design Baseline:** Approved Google Stitch UI Designs (`Executive_Command_Dashboard`, `Grievance_Management`, `Grievance_Intelligence_Detail`, `SLA_Risk_Prediction`, `Proactive_Escalation_Center`, `Duplicate_Detection`)

---

## 1. Full-Stack Architecture

### 1.1 Monorepo Directory Structure

```text
CivicPredict/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── app/
│   │   │   ├── (auth)/
│   │   │   │   └── login/page.tsx
│   │   │   ├── (dashboard)/
│   │   │   │   ├── layout.tsx                  # Persistent 248px sidebar + 64px header shell
│   │   │   │   ├── page.tsx                    # / -> Overview (Executive Command Dashboard)
│   │   │   │   ├── grievances/
│   │   │   │   │   ├── page.tsx                # Grievance Management Register
│   │   │   │   │   └── [id]/page.tsx           # Grievance Intelligence Detail
│   │   │   │   ├── sla-risk/page.tsx           # SLA Risk Prediction
│   │   │   │   ├── escalations/page.tsx        # Proactive Escalation Center
│   │   │   │   ├── duplicates/page.tsx         # Duplicate Detection & Clustering
│   │   │   │   ├── departments/page.tsx        # Department Analytics
│   │   │   │   ├── wards/page.tsx              # Ward Intelligence (MapLibre GL JS GIS)
│   │   │   │   ├── models/page.tsx             # Model Performance & Calibration
│   │   │   │   ├── audit-logs/page.tsx         # Immutable Governance Audit Logs
│   │   │   │   └── settings/page.tsx           # SLA Policies, Thresholds & Profile
│   │   │   ├── globals.css
│   │   │   └── layout.tsx
│   │   ├── components/
│   │   │   ├── ui/                             # shadcn/ui primitives (Button, Badge, Card, Table, Dialog, Select, etc.)
│   │   │   ├── layout/                         # AppShell, SidebarNav, TopHeader, NotificationPopover, GlobalSearch
│   │   │   ├── charts/                         # Recharts wrappers (VolumeTrendChart, BreachHistogram, CalibrationChart, etc.)
│   │   │   ├── maps/                           # MapLibre GL JS WardChoroplethMap & IncidentClusterLayer
│   │   │   └── common/                         # StatusBadge, RiskBadge, DataTable, StateBoundary, PaginationBar
│   │   ├── features/
│   │   │   ├── overview/
│   │   │   ├── grievances/
│   │   │   ├── prediction/
│   │   │   ├── escalations/
│   │   │   ├── duplicates/
│   │   │   ├── analytics/
│   │   │   └── auth/
│   │   ├── hooks/
│   │   │   ├── useAuth.ts
│   │   │   ├── useWebSocket.ts
│   │   │   ├── useGrievances.ts
│   │   │   └── useEscalations.ts
│   │   ├── lib/
│   │   │   ├── api-client.ts                   # Fetch wrapper with JWT refresh & error normalization
│   │   │   ├── formatters.ts                   # IST timestamps, SLA countdowns, tabular-nums helpers
│   │   │   └── utils.ts
│   │   ├── services/
│   │   │   ├── auth.service.ts
│   │   │   ├── grievances.service.ts
│   │   │   ├── predictions.service.ts
│   │   │   ├── escalations.service.ts
│   │   │   ├── duplicates.service.ts
│   │   │   ├── analytics.service.ts
│   │   │   └── models.service.ts
│   │   ├── types/
│   │   │   ├── auth.ts
│   │   │   ├── grievance.ts
│   │   │   ├── prediction.ts
│   │   │   ├── escalation.ts
│   │   │   ├── duplicate.ts
│   │   │   └── api.ts
│   │   └── styles/
│   │       └── tokens.css                      # Stitch design tokens (colors, fonts, radii)
│   ├── tests/                                  # Vitest + Playwright specs
│   ├── next.config.ts
│   ├── package.json
│   └── Dockerfile
│
├── backend/
│   ├── app/
│   │   ├── main.py                             # FastAPI app factory, lifespan, CORS, rate limiter
│   │   ├── api/
│   │   │   ├── deps.py                         # DB session, current_user, RBAC role & scope dependencies
│   │   │   └── v1/
│   │   │       ├── router.py
│   │   │       ├── auth.py
│   │   │       ├── grievances.py
│   │   │       ├── predictions.py
│   │   │       ├── escalations.py
│   │   │       ├── analytics.py
│   │   │       ├── duplicates.py
│   │   │       ├── models.py
│   │   │       ├── audit.py
│   │   │       └── ws.py                       # FastAPI WebSocket endpoint + Redis Pub/Sub listener
│   │   ├── core/
│   │   │   ├── config.py                       # Pydantic BaseSettings (env vars)
│   │   │   ├── security.py                     # Argon2id hashing, JWT encode/decode, token blocklist
│   │   │   ├── rbac.py                         # Role enum & permission matrix
│   │   │   └── exceptions.py                   # Structured RFC 7807 / JSON error handlers
│   │   ├── database/
│   │   │   ├── base.py                         # SQLAlchemy DeclarativeBase + GeoAlchemy2 types
│   │   │   └── session.py                      # AsyncEngine + async_sessionmaker
│   │   ├── models/                             # SQLAlchemy ORM models (12 entities)
│   │   ├── schemas/                            # Pydantic v2 request/response DTOs
│   │   ├── services/
│   │   │   ├── grievance_service.py
│   │   │   ├── prediction_service.py
│   │   │   ├── escalation_service.py           # Pure domain escalation state machine
│   │   │   ├── duplicate_service.py
│   │   │   ├── analytics_service.py
│   │   │   └── audit_service.py
│   │   ├── ml/
│   │   │   ├── registry.py                     # Thread-safe Joblib model loader + version metadata
│   │   │   ├── preprocessing.py                # NLTK text normalization + leakage-safe feature builder
│   │   │   ├── classifier.py                   # TF-IDF + Logistic Regression department/category router
│   │   │   ├── duplicate_detector.py           # TF-IDF cosine similarity + Haversine/PostGIS filter
│   │   │   ├── sla_predictor.py                # Calibrated GBDT/RF/LogReg SLA breach inference + SHAP/weights
│   │   │   ├── priority_scorer.py              # Configurable Dynamic Priority Score (0-100)
│   │   │   └── training/
│   │   │       ├── train_pipeline.py           # Time-aware CV training & artifact export
│   │   │       └── evaluate.py                 # Precision, Recall, F1, ROC-AUC, Brier calibration
│   │   ├── workers/
│   │   │   ├── celery_app.py                   # Celery instance + Beat schedule
│   │   │   ├── tasks_ml.py                     # Async prediction & duplicate candidate scan on intake
│   │   │   ├── tasks_escalation.py             # Scheduled SLA monitor, retry, deduplication, auto-close
│   │   │   └── tasks_notifications.py          # Officer dispatch + Redis Pub/Sub WebSocket broadcast
│   │   └── utils/
│   │       ├── pagination.py
│   │       ├── csv_export.py
│   │       └── pii.py                          # Citizen PII masking helpers
│   ├── migrations/
│   │   ├── env.py
│   │   └── versions/
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile
│
├── data/
│   ├── seed/                                   # BSCC wards GeoJSON, departments, SLA policies, demo records
│   └── raw/
├── ml_artifacts/
│   └── v2.4/                                   # Versioned joblib bundles + model_card.json
├── infrastructure/
│   ├── nginx/
│   │   └── nginx.conf
│   └── postgres/
│       └── init-postgis.sql
├── docs/
│   └── ARCHITECTURE_SPECIFICATION.md
├── docker-compose.yml
└── README.md
```

### 1.2 System Topology & Data Flow

```text
                       ┌────────────────────────────────────┐
                       │         Nginx Reverse Proxy        │
                       │  TLS · Rate Limit · WS Upgrade     │
                       └──────────┬──────────────┬──────────┘
                                  │              │
                 HTTPS / (SSR/CSR)│              │ HTTPS /api/v1/* & WSS /api/v1/ws/*
                                  ▼              ▼
                  ┌───────────────────┐    ┌─────────────────────────────────┐
                  │  Next.js Frontend │    │         FastAPI Backend         │
                  │  App Router + TS  │◄──►│  REST API · RBAC · WebSockets   │
                  │  shadcn · Recharts│    │  SQLAlchemy · ML Registry       │
                  │  MapLibre GL JS   │    └──────┬──────────────────┬───────┘
                  └───────────────────┘           │                  │
                                                  │ Async SQL        │ Pub/Sub & Queue
                                                  ▼                  ▼
                  ┌───────────────────┐    ┌──────────────┐   ┌──────────────┐
                  │   ML Artifacts    │◄──►│  PostgreSQL  │   │    Redis     │
                  │  Joblib (v2.4)    │    │  + PostGIS   │   │ Broker/Cache │
                  └────────▲──────────┘    └──────▲───────┘   └──────▲───────┘
                           │                      │                  │
                           └──────────┬───────────┴──────────┬───────┘
                                      │                      │
                               ┌──────┴──────────────────────┴──────┐
                               │     Celery Beat + Celery Workers   │
                               │  ml_inference · sla_monitor · notif│
                               └────────────────────────────────────┘
```

### 1.3 Migration of Existing Python Logic
Any pre-existing Python scripts (TF-IDF vectorizers, NLTK stopword/lemmatization helpers, SLA calculations, duplicate cosine similarity, or scikit-learn training routines) are refactored without altering mathematical behavior:
- **Pure logic extraction**: Text preprocessing, feature calculation, and threshold math move into `backend/app/ml/` as stateless Python modules with Pydantic input/output contracts.
- **Persistence decoupling**: Any SQLite/CSV calls are replaced by SQLAlchemy repository calls in `backend/app/services/`.
- **UI decoupling**: Any Streamlit/script prints are removed; outputs are returned as typed Pydantic schemas and persisted into `prediction_history` / `duplicate_links` / `escalation_history`.

---

## 2. Database Design & ER Diagram (PostgreSQL + PostGIS)

### 2.1 Entity-Relationship Diagram

```mermaid
erDiagram
    roles ||--o{ users : "assigned_to"
    departments ||--o{ users : "employs"
    wards ||--o{ users : "jurisdiction"
    departments ||--o{ sla_policies : "governs"
    departments ||--o{ grievances : "routed_to"
    wards ||--o{ grievances : "located_in"
    sla_policies ||--o{ grievances : "applies_policy"
    grievances ||--o{ grievance_assignments : "assigned_via"
    users ||--o{ grievance_assignments : "assigned_officer"
    grievances ||--o{ prediction_history : "scored_by"
    model_metadata ||--o{ prediction_history : "generated_by"
    grievances ||--o{ escalation_history : "triggers"
    users ||--o{ escalation_history : "target_or_ack_by"
    grievances ||--o{ duplicate_links : "master_incident"
    grievances ||--o{ duplicate_links : "candidate_duplicate"
    users ||--o{ duplicate_links : "reviewed_by"
    users ||--o{ audit_logs : "actor"
```

### 2.2 Relational Schema, PostGIS Types & Constraints

1. **`roles`**
   - `id` (`SMALLSERIAL PRIMARY KEY`)
   - `name` (`VARCHAR(64) UNIQUE NOT NULL`) — `SYSTEM_ADMIN`, `MUNICIPAL_ADMIN`, `DEPARTMENT_OFFICER`, `WARD_OFFICER`, `SUPERVISOR`
   - `permissions` (`JSONB NOT NULL`) — granular capability map
   - `created_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`)

2. **`departments`**
   - `id` (`SERIAL PRIMARY KEY`)
   - `code` (`VARCHAR(32) UNIQUE NOT NULL`) — e.g. `PHEO`, `SWM`, `ROADS_DRAIN`, `LIGHTING`, `ENFORCEMENT`
   - `name` (`VARCHAR(128) NOT NULL`) — e.g. `Water Supply (PHEO)`
   - `head_officer_id` (`UUID NULL`)
   - `is_active` (`BOOLEAN NOT NULL DEFAULT TRUE`)

3. **`wards`**
   - `id` (`SERIAL PRIMARY KEY`)
   - `ward_number` (`INTEGER UNIQUE NOT NULL`) — e.g. `11`, `16`, `24`, `38`
   - `name` (`VARCHAR(128) NOT NULL`) — e.g. `Saheed Nagar`, `Patia North`
   - `zone` (`VARCHAR(64) NOT NULL`)
   - `boundary` (`GEOMETRY(MultiPolygon, 4326) NOT NULL`) — **GIST index**
   - `centroid` (`GEOMETRY(Point, 4326) NOT NULL`) — **GIST index**
   - `population_density` (`INTEGER NOT NULL DEFAULT 0`)

4. **`users`**
   - `id` (`UUID PRIMARY KEY DEFAULT gen_random_uuid()`)
   - `employee_code` (`VARCHAR(32) UNIQUE NOT NULL`)
   - `full_name` (`VARCHAR(128) NOT NULL`)
   - `email` (`VARCHAR(255) UNIQUE NOT NULL`)
   - `designation` (`VARCHAR(128) NOT NULL`) — e.g. `Addl. Commissioner`
   - `password_hash` (`TEXT NOT NULL`) — Argon2id
   - `role_id` (`SMALLINT NOT NULL REFERENCES roles(id)`)
   - `department_id` (`INTEGER NULL REFERENCES departments(id)`)
   - `ward_id` (`INTEGER NULL REFERENCES wards(id)`)
   - `is_active` (`BOOLEAN NOT NULL DEFAULT TRUE`)
   - `last_login_at` (`TIMESTAMPTZ NULL`)
   - `created_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`)

5. **`sla_policies`** *(Explicitly separates Statutory vs Operational SLAs)*
   - `id` (`SERIAL PRIMARY KEY`)
   - `department_id` (`INTEGER NOT NULL REFERENCES departments(id)`)
   - `category` (`VARCHAR(100) NOT NULL`)
   - `statutory_sla_hours` (`INTEGER NOT NULL CHECK (statutory_sla_hours > 0)`) — legal citizen charter deadline (e.g., 24h)
   - `operational_target_hours` (`INTEGER NOT NULL CHECK (operational_target_hours > 0)`) — stricter internal BSCC target (e.g., 18h)
   - `level1_risk_threshold` (`NUMERIC(4,3) NOT NULL DEFAULT 0.750 CHECK (level1_risk_threshold BETWEEN 0 AND 1)`)
   - `level2_overdue_minutes` (`INTEGER NOT NULL DEFAULT 0`)
   - `effective_from` (`TIMESTAMPTZ NOT NULL`)
   - `is_active` (`BOOLEAN NOT NULL DEFAULT TRUE`)
   - `UNIQUE (department_id, category, effective_from)`

6. **`grievances`**
   - `id` (`UUID PRIMARY KEY DEFAULT gen_random_uuid()`)
   - `complaint_code` (`VARCHAR(32) UNIQUE NOT NULL`) — e.g. `BMC-2026-04812`
   - `title` (`VARCHAR(255) NOT NULL`)
   - `description` (`TEXT NOT NULL`)
   - `category` (`VARCHAR(100) NOT NULL`)
   - `department_id` (`INTEGER NOT NULL REFERENCES departments(id)`)
   - `ward_id` (`INTEGER NOT NULL REFERENCES wards(id)`)
   - `sla_policy_id` (`INTEGER NOT NULL REFERENCES sla_policies(id)`)
   - `location` (`GEOMETRY(Point, 4326) NOT NULL`) — **GIST index** for PostGIS radius duplicate search
   - `address_text` (`VARCHAR(255) NOT NULL`)
   - `citizen_name_encrypted` (`BYTEA NULL`) — PII encrypted at rest
   - `citizen_phone_hash` (`VARCHAR(64) NULL`)
   - `official_status` (`VARCHAR(32) NOT NULL CHECK (official_status IN ('PENDING','ASSIGNED','IN_PROGRESS','ESCALATED','RESOLVED','CLOSED'))`)
   - `priority_tier` (`VARCHAR(16) NOT NULL CHECK (priority_tier IN ('CRITICAL','HIGH','MEDIUM','LOW'))`)
   - `submitted_at` (`TIMESTAMPTZ NOT NULL`)
   - `assigned_at` (`TIMESTAMPTZ NULL`)
   - `operational_deadline_at` (`TIMESTAMPTZ NOT NULL`)
   - `statutory_deadline_at` (`TIMESTAMPTZ NOT NULL`)
   - `resolved_at` (`TIMESTAMPTZ NULL`)
   - `latest_breach_probability` (`NUMERIC(5,4) NULL`) — cached read-only ML indicator; never overrides `official_status`
   - `latest_risk_category` (`VARCHAR(16) NULL CHECK (latest_risk_category IN ('HIGH','MEDIUM','LOW'))`)
   - `latest_priority_score` (`SMALLINT NULL CHECK (latest_priority_score BETWEEN 0 AND 100)`)
   - `is_master_incident` (`BOOLEAN NOT NULL DEFAULT TRUE`)
   - `created_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`)
   - `updated_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`)
   - **Indexes**: `idx_grievances_status_deadline (official_status, statutory_deadline_at)`, `idx_grievances_dept_ward (department_id, ward_id)`, `idx_grievances_risk_desc (latest_breach_probability DESC NULLS LAST)`, `idx_grievances_location GIST(location)`, `idx_grievances_submitted_brin BRIN(submitted_at)`.

7. **`grievance_assignments`**
   - `id` (`UUID PRIMARY KEY DEFAULT gen_random_uuid()`)
   - `grievance_id` (`UUID NOT NULL REFERENCES grievances(id) ON DELETE CASCADE`)
   - `assigned_to_user_id` (`UUID NOT NULL REFERENCES users(id)`)
   - `assigned_by_user_id` (`UUID NULL REFERENCES users(id)`)
   - `routing_source` (`VARCHAR(32) NOT NULL CHECK (routing_source IN ('ML_CLASSIFIER','MANUAL_OFFICER','ESCALATION_REASSIGN'))`)
   - `routing_confidence` (`NUMERIC(5,4) NULL`)
   - `notes` (`TEXT NULL`)
   - `assigned_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`)
   - `is_current` (`BOOLEAN NOT NULL DEFAULT TRUE`)
   - **Partial Unique Index**: `UNIQUE (grievance_id) WHERE is_current = TRUE`

8. **`model_metadata`**
   - `id` (`SERIAL PRIMARY KEY`)
   - `model_name` (`VARCHAR(64) NOT NULL`) — e.g. `sla_breach_gbdt`, `tfidf_dept_classifier`
   - `version` (`VARCHAR(32) NOT NULL`) — e.g. `v2.4`
   - `algorithm` (`VARCHAR(64) NOT NULL`)
   - `artifact_path` (`TEXT NOT NULL`)
   - `metrics` (`JSONB NOT NULL`) — `{"precision": 0.88, "recall": 0.85, "f1": 0.86, "roc_auc": 0.93, "brier_score": 0.089}`
   - `feature_schema` (`JSONB NOT NULL`)
   - `trained_at` (`TIMESTAMPTZ NOT NULL`)
   - `is_active` (`BOOLEAN NOT NULL DEFAULT FALSE`)
   - `UNIQUE (model_name, version)`

9. **`prediction_history`**
   - `id` (`UUID PRIMARY KEY DEFAULT gen_random_uuid()`)
   - `grievance_id` (`UUID NOT NULL REFERENCES grievances(id) ON DELETE CASCADE`)
   - `model_id` (`INTEGER NOT NULL REFERENCES model_metadata(id)`)
   - `breach_probability` (`NUMERIC(5,4) NOT NULL CHECK (breach_probability BETWEEN 0 AND 1)`)
   - `risk_category` (`VARCHAR(16) NOT NULL CHECK (risk_category IN ('HIGH','MEDIUM','LOW'))`)
   - `confidence_score` (`NUMERIC(5,4) NOT NULL`)
   - `dynamic_priority_score` (`SMALLINT NOT NULL CHECK (dynamic_priority_score BETWEEN 0 AND 100)`)
   - `contributing_factors` (`JSONB NOT NULL`) — array of `{factor, value, impact}`
   - `feature_snapshot` (`JSONB NOT NULL`) — point-in-time operational features for auditability & leakage prevention
   - `predicted_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`)
   - **Index**: `idx_pred_grievance_time (grievance_id, predicted_at DESC)`

10. **`escalation_history`**
    - `id` (`UUID PRIMARY KEY DEFAULT gen_random_uuid()`)
    - `grievance_id` (`UUID NOT NULL REFERENCES grievances(id) ON DELETE CASCADE`)
    - `escalation_level` (`SMALLINT NOT NULL CHECK (escalation_level IN (1, 2))`) — `1`: Proactive Pre-Breach, `2`: Critical Overdue
    - `trigger_type` (`VARCHAR(32) NOT NULL CHECK (trigger_type IN ('PROACTIVE_ML','STATUTORY_OVERDUE','MANUAL_OFFICER'))`)
    - `status` (`VARCHAR(24) NOT NULL CHECK (status IN ('ACTIVE','ACKNOWLEDGED','RESOLVED','AUTO_CLOSED'))`)
    - `target_officer_id` (`UUID NOT NULL REFERENCES users(id)`)
    - `acknowledged_by_id` (`UUID NULL REFERENCES users(id)`)
    - `trigger_breach_probability` (`NUMERIC(5,4) NULL`)
    - `sla_remaining_minutes` (`INTEGER NOT NULL`)
    - `dedup_key` (`VARCHAR(128) UNIQUE NOT NULL`) — prevents duplicate alerts for same incident/level/window
    - `escalated_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`)
    - `acknowledged_at` (`TIMESTAMPTZ NULL`)
    - `resolved_at` (`TIMESTAMPTZ NULL`)
    - `resolution_note` (`TEXT NULL`)
    - **Index**: `idx_esc_active_level (status, escalation_level, escalated_at DESC)`

11. **`duplicate_links`**
    - `id` (`UUID PRIMARY KEY DEFAULT gen_random_uuid()`)
    - `master_grievance_id` (`UUID NOT NULL REFERENCES grievances(id) ON DELETE CASCADE`)
    - `candidate_grievance_id` (`UUID NOT NULL REFERENCES grievances(id) ON DELETE CASCADE`)
    - `tfidf_cosine_similarity` (`NUMERIC(5,4) NOT NULL CHECK (tfidf_cosine_similarity BETWEEN 0 AND 1)`)
    - `spatial_distance_meters` (`NUMERIC(8,2) NOT NULL CHECK (spatial_distance_meters >= 0)`)
    - `temporal_delta_minutes` (`INTEGER NOT NULL`)
    - `review_status` (`VARCHAR(24) NOT NULL CHECK (review_status IN ('PENDING_REVIEW','CONFIRMED_DUPLICATE','MARKED_DISTINCT'))`)
    - `reviewed_by_user_id` (`UUID NULL REFERENCES users(id)`)
    - `reviewed_at` (`TIMESTAMPTZ NULL`)
    - `created_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`)
    - `CHECK (master_grievance_id <> candidate_grievance_id)`
    - `UNIQUE (master_grievance_id, candidate_grievance_id)`

12. **`audit_logs`** *(Append-only immutable governance log)*
    - `id` (`BIGSERIAL PRIMARY KEY`)
    - `actor_user_id` (`UUID NULL REFERENCES users(id)`) — NULL when system/Celery worker
    - `actor_type` (`VARCHAR(24) NOT NULL CHECK (actor_type IN ('USER','ML_ENGINE','ESCALATION_WORKER','SYSTEM'))`)
    - `action` (`VARCHAR(64) NOT NULL`) — e.g. `GRIEVANCE_STATUS_UPDATED`, `ESCALATION_TRIGGERED`, `DUPLICATE_CONFIRMED`
    - `entity_type` (`VARCHAR(48) NOT NULL`)
    - `entity_id` (`VARCHAR(64) NOT NULL`)
    - `before_state` (`JSONB NULL`)
    - `after_state` (`JSONB NULL`)
    - `ip_address` (`INET NULL`)
    - `created_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`)
    - **Index**: `idx_audit_entity (entity_type, entity_id, created_at DESC)`, `idx_audit_time (created_at DESC)`

### 2.3 Migration Strategy (Alembic)
1. `0001_enable_postgis_and_extensions.py` — `CREATE EXTENSION IF NOT EXISTS postgis; CREATE EXTENSION IF NOT EXISTS pgcrypto;`
2. `0002_core_org_and_rbac.py` — `roles`, `departments`, `wards`, `users`, `sla_policies`.
3. `0003_grievances_and_assignments.py` — `grievances`, `grievance_assignments`, GIST & BRIN indexes.
4. `0004_ml_escalation_duplicates_audit.py` — `model_metadata`, `prediction_history`, `escalation_history`, `duplicate_links`, `audit_logs`.
5. Expand-and-contract pattern for zero-downtime schema evolution (`alembic upgrade head` in pre-start entrypoint container, never `Base.metadata.create_all()` in production).

---

## 3. API Specification (FastAPI `/api/v1`)

### 3.1 Conventions, Validation & Error Schema
- **Envelope**: Paginated lists return `{ "items": [...], "total": int, "page": int, "page_size": int, "total_pages": int }`. Single entities return typed JSON objects.
- **Error Format**:
  ```json
  {
    "error": {
      "code": "FORBIDDEN_RESOURCE_SCOPE",
      "message": "Department Officer cannot escalate grievances outside assigned department.",
      "details": [],
      "request_id": "req_9f8a21c"
    }
  }
  ```
- **Standard Status Codes**: `400` Bad Request, `401` Unauthorized (expired/invalid JWT), `403` Forbidden (RBAC failure), `404` Not Found, `409` Conflict (duplicate already linked / alert already resolved), `422` Unprocessable Entity (Pydantic validation), `429` Too Many Requests, `500` Internal Server Error.

### 3.2 Endpoint Contracts

#### Authentication
- **`POST /api/v1/auth/login`** (Public, Rate-limited 5/min/IP)
  - Body: `{ "email": "a.mohanty@bscc.gov.in", "password": "..." }`
  - Response `200`: `{ "access_token": "...", "token_type": "bearer", "expires_in": 900, "user": UserProfile }` + sets `HttpOnly` refresh cookie.
- **`POST /api/v1/auth/refresh`** (Refresh Cookie)
  - Rotates refresh token, checks Redis revocation list, returns new `access_token`.
- **`GET /api/v1/auth/me`** (Authenticated)
  - Response `200`: `{ "id": "uuid", "full_name": "A. Mohanty", "designation": "Addl. Commissioner", "role": "MUNICIPAL_ADMIN", "department_id": null, "ward_id": null, "permissions": [...] }`.

#### Grievances
- **`GET /api/v1/grievances`** (Authenticated; scoped by role for Dept/Ward officers)
  - Query: `search`, `category`, `department_id`, `ward_id`, `risk_tier` (`HIGH|MEDIUM|LOW`), `status`, `sort` (`breach_prob_desc|sla_asc|submitted_desc`), `page=1`, `page_size=7`.
  - Response `200`: Paginated list of `GrievanceSummary` including `complaint_code`, `category`, `description`, `ward_name`, `department_name`, `submitted_at`, `official_status`, `priority_tier`, `sla_remaining_minutes`, `latest_breach_probability`, `latest_risk_category`.
- **`POST /api/v1/grievances`** (Authenticated: Admin, Supervisor, Ward/Dept Officer, Intake Service)
  - Body: `{ "title", "description", "category?", "ward_id", "latitude", "longitude", "address_text", "citizen_name?", "citizen_phone?" }`
  - Server computes `statutory_deadline_at` & `operational_deadline_at` from `sla_policies`, invokes ML classifier if `category` omitted, persists grievance, enqueues Celery `run_ml_intake_pipeline`, returns `201 Created`.
- **`GET /api/v1/grievances/{id}`** (Authenticated; ID can be UUID or `complaint_code`)
  - Response `200`: `GrievanceDetail` containing official record, assignment/resolution timeline, linked/candidate duplicate references, and latest AI prediction snapshot (`breach_probability`, `dynamic_priority_score`, `contributing_factors`, `recommended_action`).
- **`PATCH /api/v1/grievances/{id}`** (Authenticated: Assigned Dept/Ward Officer, Supervisor, Municipal Admin)
  - Body: `{ "official_status"?: "...", "priority_tier"?: "...", "department_id"?: int, "assigned_officer_id"?: uuid, "resolution_note"?: string }`
  - Updates official record inside DB transaction, writes `audit_logs`, and if `official_status == 'RESOLVED'`, triggers escalation auto-closure.
- **`GET /api/v1/grievances/export`** (Authenticated) — Streams `text/csv` matching current filters.

#### Predictions
- **`POST /api/v1/predictions/predict`** (Authenticated: Internal/Officer/Admin)
  - Body: `{ "grievance_id": "uuid", "force_recompute": false }`
  - Response `200`:
    ```json
    {
      "complaint_id": "BMC-2026-04812",
      "breach_probability": 0.894,
      "risk_category": "HIGH",
      "confidence_score": 0.926,
      "dynamic_priority_score": 92,
      "contributing_factors": [
        { "factor": "SLA Window Elapsed (81%)", "impact": 0.31, "normalized_weight": 0.84 }
      ],
      "model_version": "v2.4",
      "prediction_timestamp": "2026-11-30T09:15:00+05:30"
    }
    ```
- **`GET /api/v1/predictions`** (Authenticated) — Filterable by `risk_category`, `department_id`, `min_probability`, `page`, `page_size`. Returns high-risk queue + probability histogram buckets.
- **`GET /api/v1/predictions/{id}`** (Authenticated) — Returns full prediction audit record and `feature_snapshot`.

#### Escalations
- **`GET /api/v1/escalations`** (Authenticated)
  - Query: `level` (`1|2`), `status` (`ACTIVE|ACKNOWLEDGED`), `page`, `page_size`.
  - Response `200`: Summary counts (`level2_count`, `level1_count`, `overdue_count`, `acknowledged_today_count`, `avg_response_minutes`) + `items`.
- **`POST /api/v1/escalations/{id}/acknowledge`** (Authenticated: Assigned Dept/Ward Officer, Supervisor, Municipal Admin)
  - Body: `{ "note": "Field crew dispatched with valve shutoff unit." }`
  - Transitions `ACTIVE -> ACKNOWLEDGED`, records `acknowledged_at`, logs audit trail, broadcasts `escalation.updated` over WebSocket.
- **`POST /api/v1/escalations/{id}/resolve`** (Authenticated)
  - Body: `{ "resolution_note": "..." }` — Marks escalation resolved and updates grievance resolution timeline inside a single transaction.
- **`POST /api/v1/escalations/manual`** (Authenticated: Supervisor, Municipal Admin)
  - Body: `{ "grievance_id": "uuid", "level": 1 | 2, "reason": "..." }` — Triggered from `Escalate to Nodal Officer` / `Trigger Proactive Escalation` buttons.
- **`GET /api/v1/escalations/history`** (Authenticated) — Returns recent acknowledged/resolved escalations.

#### Analytics
- **`GET /api/v1/analytics/overview`** (Authenticated)
  - Query: `window_days=30`.
  - Response `200`: 6 KPI metrics (`total`, `pending`, `resolved`, `sla_breaches`, `high_risk_ai`, `avg_resolution_hours`), `volume_trend_30d[]`, `risk_distribution`, `department_load[]`, `weekly_sla_compliance[]`, `ward_highlights[]`.
- **`GET /api/v1/analytics/departments`** (Authenticated) — Per-department pending load, risk tier split (High/Med/Low), SLA compliance %, avg resolution time.
- **`GET /api/v1/analytics/wards`** (Authenticated) — GeoJSON FeatureCollection of BSCC wards + active count, high-risk count, SLA compliance %, spatial hotspot coordinates.

#### Duplicates
- **`GET /api/v1/duplicates`** (Authenticated)
  - Query: `status` (`PENDING_REVIEW|CONFIRMED_DUPLICATE`), `page`, `page_size`.
  - Response `200`: Summary metrics (`pending_clusters`, `confirmed_links`, `avg_text_similarity`, `avg_spatial_proximity_m`) + grouped Master Incident clusters with candidate list.
- **`POST /api/v1/duplicates/{id}/link`** (Authenticated: Officer, Supervisor, Municipal Admin)
  - Body: `{ "decision": "CONFIRM_LINK" | "MARK_DISTINCT", "note"?: string }`
  - Updates `duplicate_links.review_status`, preserves candidate complaint (never deletes), logs `audit_logs`, returns updated cluster stats.

#### Model Monitoring, Audit & Settings
- **`GET /api/v1/models/metrics`** (Authenticated) — Precision, Recall, F1, ROC-AUC, Brier score, historical vs predicted weekly calibration series, feature importances.
- **`GET /api/v1/models/metadata`** (Authenticated) — Active and archived model versions, training dates, dataset sizes, feature schema.
- **`GET /api/v1/audit-logs`** (Authenticated: Municipal Admin, System Admin, Supervisor) — Paginated filterable audit stream.
- **`GET /api/v1/settings/sla-policies`** & **`PATCH /api/v1/settings/sla-policies/{id}`** (System Admin, Municipal Admin).

---

## 4. Frontend Component Hierarchy (Next.js + TypeScript + Tailwind + shadcn/ui)

### 4.1 Design Token Fidelity
- **Fonts**: `Red Hat Text` (`font-display`, `font-headline`, `font-title`), `Instrument Sans` (`font-body`, `font-label`), `Red Hat Mono` (`font-mono` + `tabular-nums`).
- **Palette**: Canvas `#F5F7FA`, Surface `#FFFFFF` / `#F8FAFC`, Sidebar `#142B45`, Primary CTA `#142B45`, Secondary Accent `#2563EB`, Semantic `Success #15803D`, `Warning #B45309`, `Critical #B91C1C`, `Info #1D4ED8`.
- **Component Primitives**: Built on `shadcn/ui` (`Table`, `Select`, `Dialog`, `Sheet`, `Popover`, `Tabs`, `Progress`, `Skeleton`, `Toast`) styled with `rounded-md` (`6px`–`8px`), 1px `#CBD5E1` borders, and `Lucide React` icons.

### 4.2 Component Tree

```text
RootLayout
└── AuthProvider + WebSocketProvider
    └── DashboardShell (/app/(dashboard)/layout.tsx)
        ├── SidebarNav (248px fixed, collapsible drawer on mobile)
        │   ├── BrandLockup ("CivicPredict · TX-MGT-03 · BSCC")
        │   ├── NavLinks (10 routes + live Escalation count badge)
        │   └── EngineStatusFooter ("ML Engine v2.4 · PostgreSQL/PostGIS")
        ├── TopHeader (64px sticky)
        │   ├── BreadcrumbTitle
        │   ├── GlobalSearchCommand (debounced search -> /grievances/[id] or filter)
        │   ├── ConnectionStatusIndicator (WS live status)
        │   ├── NotificationBellPopover (unread active escalations)
        │   └── UserProfileMenu (name, role, logout)
        └── PageViewport
            ├── OverviewPage
            │   ├── KpiSummaryGrid (6 KPI cards)
            │   ├── VolumeTrendChart (Recharts LineChart)
            │   ├── ActiveRiskDistributionCard
            │   ├── DepartmentLoadBarCard (Recharts horizontal BarChart)
            │   ├── SlaComplianceBarCard (Recharts BarChart + 90% ReferenceLine)
            │   ├── HighPriorityGrievancesTable
            │   ├── LiveEscalationFeed
            │   └── WardOperationalStrip
            ├── GrievanceManagementPage
            │   ├── GrievanceFilterToolbar (Search, 5 Selects, Sort, Export CSV)
            │   ├── GrievanceDataTable (sortable columns, row click -> detail)
            │   └── PaginationFooter
            ├── GrievanceDetailPage
            │   ├── ContextualDetailHeader (Back, ID, Official Status, Escalate CTA)
            │   ├── OfficialComplaintCard (Citizen description + 6-field metadata + status update)
            │   ├── ResolutionTimeline
            │   ├── PotentialDuplicatesCard (Review & Link actions)
            │   └── AiRiskAssessmentPanel (border-2 #2563EB, notice banner, Breach %, Priority Score, Factors, Trigger Escalation)
            ├── SlaRiskPredictionPage
            │   ├── RiskTierCards (High/Med/Low)
            │   ├── BreachProbabilityHistogram (Recharts BarChart + 75% Cutoff ReferenceLine)
            │   ├── DepartmentRiskStackedBars
            │   ├── HistoricalVsPredictedChart (Recharts LineChart)
            │   ├── ModelExplainabilityCard (Precision/Recall/F1/ROC-AUC)
            │   └── HighRiskComplaintsTable
            ├── ProactiveEscalationPage
            │   ├── EscalationSummaryStrip (4 KPI cards)
            │   ├── EscalationFilterTabs (All Active / Level 2 / Level 1)
            │   ├── EscalationAlertCard[] (Acknowledge Alert / Mark Resolved)
            │   └── EscalationHistorySidebar
            ├── DuplicateDetectionPage
            │   ├── AccountabilityPolicyBanner
            │   ├── DuplicateSummaryCards (4 KPI cards)
            │   └── MasterIncidentClusterCard[] (Mark Distinct / Confirm & Link to Master)
            ├── WardIntelligencePage
            │   ├── WardChoroplethMap (MapLibre GL JS GeoJSON polygons + cluster markers)
            │   └── WardDrilldownPanel
            └── DepartmentAnalytics / ModelPerformance / AuditLogs / Settings Pages
```

### 4.3 Core TypeScript Interfaces (`frontend/src/types/`)

```typescript
export type OfficialStatus = 'PENDING' | 'ASSIGNED' | 'IN_PROGRESS' | 'ESCALATED' | 'RESOLVED' | 'CLOSED';
export type RiskCategory = 'HIGH' | 'MEDIUM' | 'LOW';
export type PriorityTier = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';

export interface ContributingFactor {
  factor: string;
  impact: number;           // e.g. +0.31
  normalized_weight: number; // 0..1 bar width
}

export interface PredictionResult {
  complaint_id: string;
  breach_probability: number;
  risk_category: RiskCategory;
  confidence_score: number;
  dynamic_priority_score: number;
  contributing_factors: ContributingFactor[];
  recommended_action: string;
  model_version: string;
  prediction_timestamp: string;
}

export interface GrievanceSummary {
  id: string;
  complaint_code: string;
  category: string;
  description: string;
  ward_number: number;
  ward_name: string;
  department_name: string;
  submitted_at: string;
  official_status: OfficialStatus;
  priority_tier: PriorityTier;
  sla_remaining_minutes: number;
  latest_breach_probability: number;
  latest_risk_category: RiskCategory;
}

export interface EscalationAlert {
  id: string;
  grievance_id: string;
  complaint_code: string;
  title: string;
  ward_label: string;
  escalation_level: 1 | 2;
  trigger_type: 'PROACTIVE_ML' | 'STATUTORY_OVERDUE' | 'MANUAL_OFFICER';
  status: 'ACTIVE' | 'ACKNOWLEDGED' | 'RESOLVED' | 'AUTO_CLOSED';
  officer_name: string;
  officer_designation: string;
  breach_probability: number;
  sla_remaining_minutes: number;
  escalated_at: string;
}

export interface DuplicateCluster {
  master_grievance: GrievanceSummary;
  candidates: Array<{
    link_id: string;
    grievance: GrievanceSummary;
    tfidf_cosine_similarity: number;
    spatial_distance_meters: number;
    review_status: 'PENDING_REVIEW' | 'CONFIRMED_DUPLICATE' | 'MARKED_DISTINCT';
  }>;
}
```

### 4.4 State Management & Boundary Pattern
- **API Services**: Every view reads through `services/*.service.ts` + TanStack Query / SWR hooks (never direct `fetch()` inside JSX).
- **UI States**: Every data widget renders explicit `Loading` (geometry-matched `<Skeleton />`), `Empty` (actionable prompt), `Error` (retry button + structured message), and `Success` (toast + optimistic/WebSocket-reconciled cache invalidation).

---

## 5. Page-to-API Mapping

| Frontend Route | Stitch Screen | Initial Load APIs | Mutation / Action APIs | WebSocket Events | Allowed Roles |
|---|---|---|---|---|---|
| `/login` | Auth View | — | `POST /auth/login` | — | Public |
| `/` | Executive Command Dashboard | `GET /analytics/overview`, `GET /grievances?page_size=4&sort=breach_prob_desc`, `GET /escalations?page_size=3` | — | `grievance.created`, `escalation.created`, `prediction.updated` | All Authenticated |
| `/grievances` | Grievance Management | `GET /grievances` | `POST /grievances`, `GET /grievances/export` | `grievance.updated`, `prediction.updated` | All Authenticated (scoped) |
| `/grievances/[id]` | Grievance Intelligence Detail | `GET /grievances/{id}` | `PATCH /grievances/{id}`, `POST /predictions/predict`, `POST /escalations/manual`, `POST /duplicates/{id}/link` | `grievance.updated`, `escalation.created` | All Authenticated (scoped) |
| `/sla-risk` | SLA Risk Prediction | `GET /predictions`, `GET /models/metrics` | `POST /predictions/predict` | `prediction.updated` | All Authenticated |
| `/escalations` | Proactive Escalation Center | `GET /escalations`, `GET /escalations/history` | `POST /escalations/{id}/acknowledge`, `POST /escalations/{id}/resolve` | `escalation.created`, `escalation.updated` | All Authenticated (actions: Officer+) |
| `/duplicates` | Duplicate Detection | `GET /duplicates` | `POST /duplicates/{id}/link` | `duplicate.detected` | Officer, Supervisor, Admins |
| `/departments` | Department Analytics | `GET /analytics/departments` | — | `grievance.updated` | Supervisor, Dept Officer, Admins |
| `/wards` | Ward Intelligence (GIS) | `GET /analytics/wards` | — | `grievance.created`, `escalation.created` | All Authenticated |
| `/models` | Model Performance | `GET /models/metrics`, `GET /models/metadata` | — | — | Municipal Admin, System Admin |
| `/audit-logs` | Audit Logs | `GET /audit-logs` | — | `audit.appended` | Supervisor, Municipal Admin, System Admin |
| `/settings` | Settings | `GET /auth/me`, `GET /settings/sla-policies` | `PATCH /settings/sla-policies/{id}` | — | All (`PATCH`: Admins only) |

---

## 6. Machine Learning Integration Contracts

### 6.1 Independent ML Service Layer (`backend/app/ml/`)
Loaded once per FastAPI/Celery worker process via `ModelRegistry` from `ml_artifacts/{active_version}/`:
1. **Category & Department Classification**: `NLTK` tokenization/lemmatization + `TfidfVectorizer(ngram_range=(1,2), max_features=15000)` + `LogisticRegression(class_weight='balanced')` predicting department & category with softmax confidence.
2. **Duplicate Detection**: Cosine similarity on TF-IDF grievance vectors filtered *before* scoring using PostGIS `ST_DWithin(g1.location::geography, g2.location::geography, 250)` (250m spatial radius) and `ABS(EXTRACT(EPOCH FROM g1.submitted_at - g2.submitted_at)) <= 259200` (72h temporal window). Candidates with similarity $\ge 0.78$ are written as `PENDING_REVIEW` in `duplicate_links`—never auto-closed.
3. **SLA Breach Prediction**: Offline benchmarked comparison across `LogisticRegression` (interpretable baseline), `RandomForestClassifier`, and `HistGradientBoostingClassifier` wrapped with `CalibratedClassifierCV(method='sigmoid', cv=5)` (Platt scaling). Production model (`v2.4`, ROC-AUC `0.93`) outputs calibrated probability $p \in [0, 1]$:
   - `HIGH`: $p \ge 0.75$
   - `MEDIUM`: $0.40 \le p < 0.75$
   - `LOW`: $p < 0.40$
4. **Configurable Dynamic Priority Score (0–100)**:
   $$\text{Score} = \text{round}\Big(100 \times \big(w_1 \cdot p_{\text{breach}} + w_2 \cdot r_{\text{elapsed}} + w_3 \cdot s_{\text{severity}} + w_4 \cdot d_{\text{cluster}} + w_5 \cdot w_{\text{backlog}}\big)\Big)$$
   where weights $(w_1 \dots w_5)$ default to `(0.45, 0.25, 0.15, 0.10, 0.05)` and are configurable in `sla_policies` / system settings.

### 6.2 Inference Input/Output Contract
- **Input (`MLFeaturePayload`)**: `grievance_id`, `complaint_code`, `title`, `description`, `category`, `department_id`, `ward_id`, `submitted_at`, `statutory_deadline_at`, `as_of_timestamp`, `dept_active_backlog_as_of`, `ward_active_count_as_of`, `nearby_duplicate_count_as_of`.
- **Output (`PredictionResponse`)**:
  - `complaint_id` (string, e.g. `BMC-2026-04812`)
  - `breach_probability` (float `0.0–1.0`)
  - `risk_category` (`HIGH | MEDIUM | LOW`)
  - `confidence_score` (float `0.0–1.0`)
  - `dynamic_priority_score` (int `0–100`)
  - `contributing_factors` (top 4 local feature attributions)
  - `model_version` (string, e.g. `v2.4`)
  - `prediction_timestamp` (ISO-8601 UTC/IST)

### 6.3 Target Leakage Prevention & Time-Aware Evaluation
- **Temporal Split**: Training uses strict chronological splits (`T < t_val < t_test`, zero random `train_test_split` shuffling across time).
- **Point-in-Time Feature Snapshots**: Backlog, ward load, and duplicate counts are computed exclusively using records with `submitted_at <= as_of_timestamp` and `(resolved_at IS NULL OR resolved_at > as_of_timestamp)`.
- **Banned Post-Outcome Features**: `resolved_at`, resolution notes, escalation counts, and final closure timestamps are strictly excluded from training and inference feature pipelines.

---

## 7. Background Task Architecture (Celery + Redis + WebSockets)

### 7.1 Redis Roles & Celery Queues
- **Redis DB 0**: Celery broker (`ml_inference`, `sla_monitor`, `notifications` queues).
- **Redis DB 1**: Celery result backend & idempotency/deduplication keys.
- **Redis DB 2**: Pub/Sub channel `civicpredict:ws_events` + JWT refresh revocation list.

### 7.2 Scheduled & Event-Driven Tasks
1. **`tasks_ml.process_new_grievance(grievance_id)`**: Triggered on `POST /grievances`; runs TF-IDF duplicate spatial scan + SLA breach prediction + persists `prediction_history` + publishes `prediction.updated`.
2. **`tasks_escalation.evaluate_sla_escalations()`** (Celery Beat every `5 minutes`, configurable):
   - Queries active grievances (`official_status NOT IN ('RESOLVED','CLOSED')`).
   - **Level 1 (Proactive Pre-Breach)**: `latest_breach_probability >= policy.level1_risk_threshold` OR remaining SLA $\le 25\%$ of `statutory_sla_hours`.
   - **Level 2 (Critical Overdue)**: `now() >= statutory_deadline_at + policy.level2_overdue_minutes` OR an `ACTIVE` Level 1 alert remains unacknowledged $> 120$ minutes.
   - **Deduplication**: Acquires Redis lock + writes unique `dedup_key = f"esc:{grievance_id}:L{level}"` (with partial unique constraint on open alerts) so officers never receive duplicate alerts for the same level.
   - **Retries**: `acks_late=True`, `max_retries=3`, exponential backoff (`countdown = 30 * (2 ** retries)`).
   - **Audit & Auto-Closure**: Every escalation state change writes `audit_logs`. When `grievance.official_status` transitions to `RESOLVED` or `CLOSED`, open escalations transition to `AUTO_CLOSED` with `resolved_at = now()`.
3. **WebSocket Fan-Out**: Workers publish JSON events (`escalation.created`, `escalation.updated`, `prediction.updated`, `grievance.updated`) to Redis Pub/Sub. FastAPI's background Pub/Sub subscriber pushes updates to authenticated WebSocket connections scoped by role/department/ward.

---

## 8. Authentication and Authorization Design (RBAC)

### 8.1 Roles & Scope Matrix

| Capability | System Admin | Municipal Admin | Supervisor | Department Officer | Ward Officer |
|---|---|---|---|---|---|
| View All Wards & Depts | Yes | Yes | Yes | Own Dept Only | Own Ward Only |
| Update Grievance Status | Yes | Yes | Yes | Own Dept | Own Ward |
| Trigger Manual Escalation | Yes | Yes | Yes | Own Dept | Own Ward |
| Acknowledge / Resolve Alert | Yes | Yes | Yes | Assigned Dept | Assigned Ward |
| Confirm / Link Duplicates | No (Ops) | Yes | Yes | Own Dept | Own Ward |
| Configure SLA Policies | Yes | Yes | No | No | No |
| View Model Metrics & Retrain | Yes | View Only | No | No | No |
| View Immutable Audit Logs | Yes | Yes | Read Only | No | No |
| Manage Users & Roles | Yes | No | No | No | No |

### 8.2 Security Controls
- **Passwords**: `Argon2id` via `pwdlib` (min 12 chars, complexity enforced).
- **Tokens**: Short-lived RS256/HS256 JWT Access Token (`15 min`) in memory on client + `HttpOnly`, `Secure`, `SameSite=Lax` Refresh Token (`7 days`) with rotation and Redis JTI revocation on logout or suspicious reuse.
- **Authorization Enforcement**: FastAPI `Depends(require_roles(...))` + SQLAlchemy query scoping (`apply_jurisdiction_filter(query, current_user)`) so direct IDOR requests to `/grievances/{id}` outside an officer's department/ward return `403 Forbidden`.

---

## 9. Docker & Security Architecture

### 9.1 `docker-compose.yml` Service Topology
- **`nginx`**: Reverse proxy (`80/443`), TLS termination, strict security headers (`CSP`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`), WebSocket upgrade (`Upgrade`/`Connection`) on `/api/v1/ws/`, IP rate limiting (`10r/s` general, `5r/m` `/auth/login`).
- **`frontend`**: Node 22 Alpine multi-stage Next.js standalone build (`PORT=3000`, non-root user `nextjs`).
- **`backend`**: Python 3.12 Slim FastAPI + Uvicorn workers (`PORT=8000`, non-root `appuser`), mounts `./ml_artifacts:/app/ml_artifacts:ro`.
- **`celery_worker`**: Same Python image running `celery -A app.workers.celery_app worker -Q ml_inference,sla_monitor,notifications --concurrency=4`.
- **`celery_beat`**: Singleton scheduler running `celery -A app.workers.celery_app beat`.
- **`postgres`**: `postgis/postgis:16-3.4-alpine`, persistent volume `pg_data`, healthcheck `pg_isready`.
- **`redis`**: `redis:7-alpine` with `requirepass` and AOF persistence (`redis_data`).

### 9.2 Reliability & Data Protection
- Secrets injected exclusively via `.env` / secret manager (`DATABASE_URL`, `REDIS_URL`, `JWT_PRIVATE_KEY`, `PII_ENCRYPTION_KEY`, `CORS_ORIGINS`).
- Explicit CORS allowlist (never `*` with credentials).
- Citizen PII (`citizen_name_encrypted`, `citizen_phone_hash`) encrypted at rest using Fernet/AES-GCM and redacted from logs and non-privileged exports.
- Database writes wrapped in `async with session.begin():` transactions with rollback on exception.

---

## 10. Testing Plan

1. **Backend Unit & Integration (`Pytest`)**:
   - Auth & RBAC isolation tests (verify Ward Officer gets `403` on other wards and `PATCH /settings/sla-policies`).
   - ML contract & leakage tests (verify feature builder ignores `resolved_at`, verify calibrated probability bounds `[0,1]`, verify `ROC-AUC >= 0.88` gate on golden temporal holdout set).
   - PostGIS duplicate detection tests (`ST_DWithin` 250m boundary accuracy + cosine threshold).
   - Escalation engine tests (Level 1 -> Level 2 promotion, Redis `dedup_key` idempotency, auto-closure on `RESOLVED`, Celery retry simulation).
2. **Frontend Component & Hook Tests (`Vitest` + Testing Library + MSW)**:
   - Grievance Register multi-filter + sort + pagination state sync.
   - AI Risk Assessment panel renders predictive disclaimer notice and never mutates official status label locally without server confirmation.
   - Duplicate Detection `Confirm & Link` and `Mark Distinct` optimistic UI + rollback on `409`/`500`.
3. **End-to-End Browser Tests (`Playwright`)**:
   - E2E Flow 1: Login as Municipal Admin -> Overview KPIs load -> click high-priority row -> inspect Detail -> Trigger Proactive Escalation -> verify WebSocket badge increment -> Acknowledge & Resolve in Escalation Center -> verify Audit Log entry.
   - E2E Flow 2: Duplicate Detection -> Confirm & Link -> verify Pending Clusters decrements and Confirmed Linked increments.
   - E2E Flow 3: Ward Intelligence MapLibre GL JS renders BSCC wards -> click Ward 24 -> drilldown metrics match `/analytics/wards`.

---

## 11. Incremental Development Roadmap (Antigravity Execution Order)

- **Phase 0 — Infrastructure & Repository Bootstrap**: Monorepo scaffold, `docker-compose.yml`, PostgreSQL + PostGIS container, Redis, Nginx config, Alembic initial migrations + BSCC ward GeoJSON & SLA policy seeders. *Exit Gate*: `docker compose up` healthy, `alembic upgrade head` passes.
- **Phase 1 — Auth, RBAC & Core Grievance Domain**: FastAPI auth endpoints (Argon2id + JWT rotation), RBAC dependencies, Grievance CRUD, CSV export, Audit Log middleware, Pytest RBAC suite. *Exit Gate*: All CRUD & 403 scope tests pass.
- **Phase 2 — ML Service Layer & Training Pipeline**: Port existing Python logic into `backend/app/ml/`, run time-aware training & model comparison (`LogReg` vs `RF` vs `GBDT`), export `v2.4` `joblib` artifacts, expose `/predictions/*` and `/duplicates/*`. *Exit Gate*: Temporal holdout ROC-AUC & PostGIS spatial duplicate tests pass.
- **Phase 3 — Escalation Engine, Celery Workers & WebSockets**: Implement `escalation_service.py`, Celery Beat SLA monitor, Redis deduplication, auto-closure hooks, and `/api/v1/ws/command-center` Redis Pub/Sub fan-out. *Exit Gate*: Simulated SLA breach triggers WebSocket event without duplicate alerts.
- **Phase 4 — Next.js Frontend & Stitch UI Implementation**: Build `DashboardShell` with exact Stitch tokens (`Red Hat Text`, `Instrument Sans`, `Red Hat Mono`, `#142B45`, `#2563EB`), all 6 core Stitch screens + 5 supporting views (`Department Analytics`, `Ward Intelligence` with MapLibre GL JS, `Model Performance`, `Audit Logs`, `Settings`), service layer, and WebSocket hook. *Exit Gate*: Vitest suite passes; zero dead controls.
- **Phase 5 — End-to-End Verification, Hardening & Deployment**: Full Playwright E2E suite, security audit (CORS, rate limits, PII masking, non-root containers), production Nginx + Docker build verification. *Exit Gate*: All Pytest, Vitest, and Playwright suites green.
