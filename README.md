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
| Frontend | React 19, TypeScript 5.7, Vite 8, React Router 7, Tailwind CSS 4, Capacitor Android |
| Backend | Python 3.13, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic |
| Database | PostgreSQL / Neon PostgreSQL (pgvector) |
| Caching & Pub/Sub | Redis (Distributed Rate Limiting & WebSocket Pub/Sub) |
| Vector Store | ChromaDB (dev/default) & pgvector (PostgreSQL production option) |
| Authentication | JWT (HS256 with `jti`/`typ`/`iss`), HMAC-hashed OTP, Enterprise OIDC SSO, Single-Use WS Tickets |
| AI/ML | Google Gemini (`google-genai`), Ollama fallback, Sentence Transformers, OCR |
| i18n | English (`en`) and Kannada (`kn`) via `i18next` / `react-i18next` |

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

# Install runtime dependencies (UTF-8 encoded)
pip install -r requirements.txt

# Optional: install dev/test tooling (pytest, ruff, mypy)
pip install -r requirements-dev.txt

# Optional: install AI/LLM extras (google-genai, sentence-transformers, etc.)
pip install -r requirements-ai.txt

# Configure environment (copy backend/.env.example — never commit .env!)
cp .env.example .env
# Edit .env with your own database URL, generated SECRET_KEY, SMTP, and API keys

# Optional development seeding (opt-in ONLY; never runs in staging/production)
# Set ENVIRONMENT=development, AUTO_SEED=true, SEED_ADMIN_PASSWORD, SEED_SUPER_ADMIN_PASSWORD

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

The frontend development server runs at `http://localhost:8443` by default (using `package-lock.json` as the authoritative lockfile for CI/production builds).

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

- **Never commit** `.env` files to version control.
- **Credential Rotation Notice**: Previous repository history contained exposed database and SMTP credentials in `backend/.env.example`. Although current templates use placeholders only, rotate those credentials externally and follow the history-cleanup procedure in `docs/EDU_VISION_FINAL_ENGINEERING_REPORT.md` before any public deployment.
- **Generate strong** `SECRET_KEY` for production: `python -c "import secrets; print(secrets.token_hex(32))"`
- **Public registration** strictly permits `student` and `teacher` roles; both require OTP verification and administrator approval. `admin`/`super_admin` accounts must be provisioned by administrators.
- **Account onboarding & password reset** use single-use HMAC-hashed expiring tokens (`/auth/forgot-password`, `/auth/reset-password`).
- **Uploaded files** are never served from an unauthenticated `/uploads` static mount; downloads go through authenticated ACL checks or verified short-lived HMAC signed URLs (`/api/v1/documents/content`).
- **WebSocket notifications** use single-use opaque tickets (`POST /api/v1/notifications/ws-ticket`) or first-frame auth — never long-lived JWTs in URL query strings by default.
- **Restrict CORS** origins in production (no wildcard with credentials; `ALLOW_LAN_CORS_DEV=false`).
- **Security headers** (`CSP`, `Permissions-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `HSTS` in prod) are applied to all responses.
- **Health probes** at `GET /health` (liveness) and `GET /ready` (readiness).

See [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md) for known limitations and [`docs/EDU_VISION_FINAL_ENGINEERING_REPORT.md`](docs/EDU_VISION_FINAL_ENGINEERING_REPORT.md) for the complete audit and remediation report.

## Project Status

Hardened through **Phase 54** (Full-Stack Engineering Audit & Security Remediation). CI workflow configured at `.github/workflows/ci.yml`.