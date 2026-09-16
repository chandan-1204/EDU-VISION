# EDU-VISION — Architecture Documentation

> Comprehensive architecture reference for the EDU-VISION AI-powered educational platform.

---

## 1. System Overview

EDU-VISION is an AI-powered educational intelligence platform designed for VTU (Visvesvaraya Technological University) engineering colleges. It provides a complete academic intelligence pipeline from document management and RAG-based question answering through student performance profiling, learning gap detection, personalized recommendations, faculty interventions, and institution-wide analytics.

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (React + Vite)               │
│  Landing → Auth → Student/Teacher/Admin Dashboards       │
│  RAG → Mock Exams → Performance → Notifications          │
└─────────────────────┬───────────────────────────────────┘
                      │ REST API (JSON)
┌─────────────────────▼───────────────────────────────────┐
│               Backend (FastAPI + SQLAlchemy)              │
│  Auth → RBAC → API Routers → Services → AI Pipeline      │
│  Rate Limiting → Security Headers → Error Masking         │
└─────────────────────┬──────────────────┬────────────────┘
                      │                  │
         ┌────────────▼────┐    ┌────────▼────────┐
         │  PostgreSQL DB  │    │  ChromaDB Vector │
         │  (Users, Evals, │    │  Store (Document  │
         │   Interventions)│    │   Embeddings)     │
         └─────────────────┘    └─────────────────┘
```

---

## 2. Frontend Architecture

**Stack**: React 18 + TypeScript + Vite

### Routing
- Client-side routing via `App.tsx` state machine (no react-router dependency)
- Role-dispatched dashboard: Student → `StudentDashboardPage`, Teacher → `TeacherDashboardPage`, Admin → `AdminDashboardPage`
- Public routes: `/landing`, `/login`, `/register`
- Protected routes: `/dashboard`, `/rag`, `/library`, `/testgen`, `/notifications`

### Key Pages
| Page | Role | Description |
|------|------|-------------|
| `LandingPage` | Public | Marketing page and entry point |
| `LoginPage` | Public | Email/password authentication |
| `RegisterPage` | Public | Registration with role and institution selection |
| `StudentDashboardPage` | Student | Performance, classification, gaps, recommendations |
| `TeacherDashboardPage` | Teacher | Cohort intelligence, student 360°, interventions, reports |
| `AdminDashboardPage` | Admin | Institution management, user provisioning, analytics |
| `RAGPage` | Authenticated | Document Q&A and AI-assisted learning |
| `LibraryPage` | Authenticated | Document management and study resources |
| `TestGeneratorPage` | Authenticated | Mock exam generation |
| `NotificationCenterPage` | Authenticated | Notification inbox and academic alerts |

### State Management
- `AuthContext` for authentication state (user, token, login/logout)
- `evalStore.ts` for evaluation state management
- `services/api.ts` centralized API client with JWT interceptor

---

## 3. Backend Architecture

**Stack**: FastAPI + SQLAlchemy 2.x + Pydantic v2 + PostgreSQL

### Application Structure
```
backend/
├── app/
│   ├── main.py              # FastAPI app factory, middleware, error handlers
│   ├── core/                # Configuration, JWT, security, roles, rate limiting
│   ├── api/                 # API routers and services (per-domain)
│   │   ├── auth/            # Authentication (register, login, OTP, JWT)
│   │   ├── admin/           # Admin management, provisioning, analytics
│   │   ├── student/         # Student profile, intelligence endpoints
│   │   ├── teacher/         # Teacher dashboard, interventions, reports
│   │   ├── notifications/   # Notification CRUD and alerts
│   │   ├── institution/     # Institution lookup
│   │   ├── rag/             # RAG Q&A, mock exams, uploads
│   │   └── documents/       # Document management
│   ├── ai/                  # AI pipeline modules
│   └── database/            # Models, schemas, repositories
├── alembic/                 # Database migrations
└── tests/                   # Automated test suites
```

### API Router Registration
All routers are registered in `app/api/router.py` and mounted under `/api/v1` prefix:
- `/api/v1/auth/*` — Authentication
- `/api/v1/admin/*` — Administration
- `/api/v1/students/*` — Student endpoints
- `/api/v1/teacher/*` — Teacher intelligence
- `/api/v1/notifications/*` — Notifications
- `/api/v1/institutions/*` — Institution lookup
- `/api/v1/rag/*` — RAG and exam generation
- `/api/v1/documents/*` — Document management

---

## 4. Authentication

### Flow
1. **Registration** (`POST /auth/register`) — Creates user with PENDING status, sends OTP
2. **OTP Verification** (`POST /auth/verify-otp`) — Activates account
3. **Login** (`POST /auth/login`) — Returns JWT access token
4. **Token Validation** — All protected routes use `get_current_active_user` dependency

### JWT Implementation
- Algorithm: HS256
- Token lifetime: Configurable (default 30 minutes)
- Token payload: `sub` (user UUID), `exp`, `iat`
- Implemented in `app/core/jwt.py`

### Security Layers
1. `get_current_user` — Validates JWT, loads user from DB
2. `get_current_active_user` — Checks `is_active` flag AND `AccountStatus.ACTIVE`
3. Role guards — `require_student`, `require_teacher`, `require_admin`, `require_super_admin`
4. Institution guards — `verify_institution_access`, `verify_student_access`

---

## 5. RBAC (Role-Based Access Control)

### Roles
| Role | Access Level |
|------|-------------|
| `STUDENT` | Own data only (performance, gaps, recommendations, notifications) |
| `TEACHER` | Institution-scoped student data, interventions, reports |
| `ADMIN` | Institution management, user provisioning, analytics |
| `SUPER_ADMIN` | Cross-institution access, global admin provisioning |

### Authorization Hierarchy
```
SUPER_ADMIN ⊃ ADMIN ⊃ TEACHER ⊃ STUDENT
```
- Teacher endpoints accept TEACHER, ADMIN, and SUPER_ADMIN
- Admin endpoints accept ADMIN and SUPER_ADMIN
- Super Admin endpoints accept only SUPER_ADMIN

### IDOR Protection
- `verify_student_access()` prevents students from accessing other students' data
- Teachers/Admins restricted to their own institution's students
- Cross-institution access blocked with 403

---

## 6. Multi-College Isolation

Every data query is scoped by `college_id`:
- Students see only their own data
- Teachers see only students in their institution
- Admins manage only their institution's users
- Super Admins have optional cross-institution override via `college_id` query parameter

Enforcement points:
- `verify_institution_access()` — General institution boundary check
- `verify_student_access()` — Student-specific IDOR + institution check
- Service-layer filtering by `college_id` in all list/query operations

---

## 7. Database Architecture

**Engine**: PostgreSQL via SQLAlchemy 2.x with psycopg2

### Core Models
| Model | Purpose |
|-------|---------|
| `User` | User accounts (all roles), JWT subject, college association |
| `Institution` | Colleges/universities with code and active status |
| `StudentProfile` | Academic metadata (USN, branch, semester, section) |
| `TeacherProfile` | Department and specialization |
| `Document` | Uploaded study resources with access scope |
| `Diagram` | Extracted diagrams from PDF documents |
| `EvaluationAttempt` | Student exam/evaluation records with scores and feedback |
| `FacultyIntervention` | Teacher-created intervention records with lifecycle status |
| `Notification` | Academic alerts and notifications with read status |
| `EmailOTP` | OTP verification records |

### Migration Management
- Tool: Alembic
- Current head: `cd34ef56ab78`
- Single migration chain (no branches)

---

## 8. RAG Pipeline

The Retrieval-Augmented Generation pipeline provides AI-powered document Q&A:

```
PDF Upload → OCR/Text Extraction → Chunking/Splitting
    → Embedding (vector) → ChromaDB Storage
    → Query → Retrieval → LLM Generation → Response
```

### Components (`app/ai/`)
| Module | Purpose |
|--------|---------|
| `loader.py` | PDF loading with OCR fallback |
| `ocr.py` | Image/scan-based text extraction |
| `splitter.py` | Document chunking for embedding |
| `embedder.py` | Text-to-vector embedding |
| `vector_store.py` | ChromaDB vector storage |
| `retriever.py` | Semantic similarity retrieval |
| `rag_pipeline.py` | Orchestrates the full RAG flow |
| `generator.py` | LLM-based answer generation |

### Exam Intelligence
| Module | Purpose |
|--------|---------|
| `mock_exam_generator.py` | Mock exam paper generation |
| `mock_answer_evaluator.py` | Student answer evaluation |
| `question_analyzer.py` | Question type and difficulty analysis |
| `question_requirements.py` | Marking scheme requirements |
| `scheme_retriever.py` | VTU marking scheme retrieval |
| `answer_validator.py` | Answer quality validation |
| `answer_planner.py` | Answer structure planning |
| `exam_predictor.py` | Exam topic prediction |
| `exam_readiness.py` | Readiness assessment |

---

## 9. Academic Intelligence Pipeline

The academic intelligence pipeline transforms raw evaluation data into actionable insights:

```
Evaluation Attempts → Performance Profile (Phase 33)
    → Learner Classification (Phase 34)
    → Learning Gap Detection (Phase 35)
    → Personalized Recommendations (Phase 36)
    → Teacher Intelligence View (Phase 37)
    → Faculty Interventions (Phase 38)
    → Intervention Tracking (Phase 39)
    → Academic Reports (Phase 40)
```

### Services
| Service | Phase | Location |
|---------|-------|----------|
| `performance_service.py` | 33 | `app/api/students/` |
| `classification_service.py` | 34 | `app/api/students/` |
| `gap_service.py` | 35 | `app/api/students/` |
| `recommendation_service.py` | 36 | `app/api/students/` |
| `service.py` (Teacher) | 37 | `app/api/teacher/` |
| `intervention_service.py` | 38 | `app/api/teacher/` |
| `tracking_service.py` | 39 | `app/api/teacher/` |
| `report_service.py` | 40 | `app/api/teacher/` |

---

## 10. Teacher Intelligence

Teachers have access to institution-scoped academic intelligence:

- **Dashboard Summary** — Classification distribution, gap counts, attention/enrichment cohorts
- **Student Directory** — Filterable, paginated student list with academic metadata
- **Student 360° Detail** — Complete intelligence profile for individual students
- **Intervention Directives** — Prioritized, evidence-grounded faculty interventions

---

## 11. Intervention Tracking

Faculty interventions follow a lifecycle:

```
RECOMMENDED → ACKNOWLEDGED → IN_PROGRESS → COMPLETED
                                          → DISMISSED
```

Features:
- Duplicate prevention (same student + type + topic)
- Faculty notes per intervention
- Before/after performance comparison (non-causal)
- Cohort-wide KPIs (active, completed, improved, follow-up counts)

---

## 12. Reporting

Academic reports aggregate Phases 33–39 intelligence:

- **Student 360° Report** — Individual comprehensive report
- **Cohort Report** — Institution-scoped aggregate with filters
- **Export** — Downloadable JSON with Content-Disposition headers
- **Date Filtering** — Optional `from_date`/`to_date` boundaries

---

## 13. Notifications

Application-level academic alerts and notifications:

- User-scoped notification storage
- Severity levels: INFO, LOW, MEDIUM, HIGH
- Notification types: academic alerts, intervention updates, system notifications
- Read/unread state management
- Ownership enforcement (cross-user access blocked)

---

## 14. Analytics (Institution-Wide)

Admin-scoped system analytics (Phase 43):

| Endpoint | Purpose |
|----------|---------|
| `/admin/analytics/overview` | Student count, evaluation count, classification distribution |
| `/admin/analytics/performance` | Score bands, trajectory, department breakdowns |
| `/admin/analytics/learning-needs` | Gap type frequencies, severity distribution |
| `/admin/analytics/interventions` | Intervention lifecycle, outcome observations |
| `/admin/analytics/activity` | Volume metrics (evaluations, interventions, recommendations) |

All analytics are strictly institution-scoped with optional Super Admin override.

---

## 15. Security Hardening (Phase 44)

### Middleware
- Security headers: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `X-XSS-Protection`
- Process timing: `X-Process-Time` header

### Error Handling
- Global 500 error masking — internal errors logged, clean response to client
- No stack trace, SQL, or path leakage

### Rate Limiting
- In-memory sliding window limiter (`threading.Lock()`)
- Auth endpoints: 15 req/min (login), 10 req/min (register), 5 req/min (resend-otp)
- RAG heavy endpoints: 20 req/min
- Bypassed in test environments

### File Upload Security
- Path traversal protection (`..`, `/`, `\`, null bytes)
- Extension whitelist (PDF only)
- Size limit (50 MB)
- UUID-prefixed safe filenames

### Health Probes
- `GET /health` — Liveness probe (process alive)
- `GET /ready` — Readiness probe (database connectivity)

### Production Guards
- Weak SECRET_KEY rejected in production
- Wildcard CORS with credentials rejected in production
- OpenAPI/docs disabled in production (unless DEBUG=True)
