# EDU-VISION

AI-powered educational intelligence platform for VTU engineering colleges.

---

## Overview

EDU-VISION is a full-stack academic intelligence platform that transforms raw student evaluation data into actionable educational insights. It provides an end-to-end pipeline from document management and AI-powered question answering through student performance profiling, learning gap detection, personalized recommendations, faculty interventions, and institution-wide analytics.

## Key Features

- **AI-Powered RAG** — Document upload, vector embedding, and retrieval-augmented generation for intelligent Q&A
- **Mock Exam Generation** — AI-generated exam papers from curriculum documents with automated answer evaluation
- **Student Performance Intelligence** — Null-safe performance profiling with topic breakdowns and trend analysis
- **Learner Classification** — Explainable learner profiling (Needs Improvement → High Performing)
- **Learning Gap Detection** — Prioritized, evidence-based gap diagnosis across 6 categories
- **Personalized Recommendations** — Actionable study plans with authorized resource references
- **Teacher Intelligence Dashboard** — Institution-scoped cohort analytics and student 360° views
- **Faculty Interventions** — Evidence-grounded intervention lifecycle with outcome tracking
- **Academic Reporting** — 360° student and cohort reports with export
- **Notifications & Alerts** — Application-level academic alerts with read state management
- **Institution Administration** — User provisioning, lifecycle management, and analytics
- **Multi-College Isolation** — Strict institutional boundary enforcement at every API layer
- **Security Hardening** — Rate limiting, security headers, error masking, health probes

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite |
| Backend | Python 3.13, FastAPI, SQLAlchemy 2.x, Pydantic v2 |
| Database | PostgreSQL (Relational Source of Truth) |
| Caching & Pub/Sub | Redis (Distributed Rate Limiting & Real-Time Events) |
| Vector Store | ChromaDB |
| Authentication | JWT (HS256), OTP verification, WebSocket Token Auth |
| AI/ML | LLM integration, text embedding, OCR |

## Architecture

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for detailed architecture documentation.

```
Frontend (React/Vite) ──REST API / WebSocket──> FastAPI Backend
                                                ├── PostgreSQL (relational source of truth)
                                                ├── Redis (rate limiter & pub/sub)
                                                └── ChromaDB (vector embeddings)
```

## Major Modules

| Module | Description |
|--------|-------------|
| Authentication | Registration, OTP, JWT login, active-user enforcement |
| RBAC | Student, Teacher, Admin, Super Admin role hierarchy |
| Document Management | Upload, access control, metadata management |
| RAG Pipeline | PDF → OCR → Chunk → Embed → Retrieve → Generate |
| Student Intelligence | Performance → Classification → Gaps → Recommendations |
| Teacher Intelligence | Dashboard → Student 360° → Interventions → Reports |
| Administration | User provisioning, institution management, analytics |
| Notifications | Academic alerts, read state, user-scoped inbox |
| Security | Rate limiting, headers, error masking, health probes |

## Setup Instructions

### Prerequisites

- Python 3.13+
- Node.js 18+
- PostgreSQL 14+
- Git

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp ../.env.example .env
# Edit .env with your database credentials and secret key

# Run database migrations
python -m alembic upgrade head

# Start development server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend development server runs at `http://localhost:5173` by default.

## Environment Configuration

Copy `.env.example` to `backend/.env` and configure:

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | PostgreSQL connection string | ✅ |
| `SECRET_KEY` | JWT signing secret (min 32 chars in production) | ✅ |
| `ENVIRONMENT` | `development`, `testing`, `staging`, `production` | ✅ |
| `CORS_ORIGINS` | Allowed frontend origins | ✅ |
| `UPLOAD_DIR` | File upload directory | Optional |
| `RATE_LIMIT_ENABLED` | Enable/disable rate limiting | Optional |

See `.env.example` for the complete list.

## Testing

```bash
cd backend

# Run full test suite
python -m pytest tests/ -q

# Run specific phase tests
python -m pytest tests/test_phase44_security_hardening.py -v
```

See [`docs/TESTING.md`](docs/TESTING.md) for detailed test documentation.

## Database Migrations

```bash
cd backend

# Check current migration
python -m alembic current

# Apply pending migrations
python -m alembic upgrade head

# Verify single head
python -m alembic heads
```

## Security Considerations

- **Never commit** `.env` files to version control
- **Generate strong** `SECRET_KEY` for production: `python -c "import secrets; print(secrets.token_hex(32))"`
- **Restrict CORS** origins in production (no wildcard with credentials)
- **Rate limiting** is enabled by default on authentication and heavy endpoints
- **Security headers** are applied to all responses
- **Error masking** prevents internal details from leaking in 500 responses
- **Health probes** at `GET /health` (liveness) and `GET /ready` (readiness)

See [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md) for known limitations.

## Project Status

✅ **Phase 48 Complete** — Advanced Analytics & Intervention Evidence.

All major pipeline stages implemented, hardened, and verified:
- Authentication → RBAC → Documents → RAG → Student Intelligence → Teacher Intelligence → Admin → Analytics → Security
- **Phase 46**: Redis-backed distributed sliding-window rate limiting with TTL and automatic fallback.
- **Phase 47**: Authenticated real-time WebSocket notifications with PostgreSQL as persistent source of truth.
- **Phase 48**: Deterministic analytics data quality tiers, longitudinal progression trends, evidence-aware interventions, and non-causal safeguards.