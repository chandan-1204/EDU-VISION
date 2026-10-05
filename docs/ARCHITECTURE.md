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
│  NotificationWsClient (Auto-reconnect + Unread Sync)     │
└───────────────┬───────────────────────────▲─────────────┘
                │ REST API (JSON)           │ WebSocket (WSS)
┌───────────────▼───────────────────────────┴─────────────┐
│               Backend (FastAPI + SQLAlchemy)              │
│  Auth → RBAC → API Routers → Services → AI Pipeline      │
│  Distributed Rate Limiter → WebSocket Connection Manager  │
│  Security Headers → Global Error Masking                  │
└───────┬──────────────────┬───────────────────────┬──────┘
        │                  │                       │
 ┌──────▼──────────┐ ┌─────▼───────────┐ ┌─────────▼────────┐
 │  PostgreSQL DB  │ │ ChromaDB Vector │ │  Redis Store     │
 │  (Users, Evals, │ │ Store (Document │ │  (Rate Limiter   │
 │   Notifications,│ │  Embeddings)    │ │   Sliding Window │
 │   Interventions)│ └─────────────────┘ │   & Pub/Sub)     │
 └─────────────────┘                     └──────────────────┘
```

---

## 2. Frontend Architecture

**Stack**: React 19 + TypeScript + Vite + React Router DOM (`react-router-dom` v7.18.4)

### Routing Architecture (Phase 53)
The frontend uses a centralized, declarative routing architecture powered by `react-router-dom` v7 with full HTML5 browser history, deep linking, direct URL access, and resilient page refresh support.

```
Browser Request / Direct URL
           │
           ▼
    <BrowserRouter>
           │
           ▼
    <RouteManager> ── (Hash URL migration #/... → HTML5 History; document.title sync)
           │
     ┌─────┴──────────────────────────────────────────────────────┐
     │                                                            │
Public Routes                                             Protected Routes
  ├─ / (LandingPage)                                        ├─ <ProtectedRoute> (Session Restoration Guard)
  ├─ /login (PublicOnlyRoute)                               │    │
  ├─ /register (PublicOnlyRoute)                            │    ├─ <StudentRoute> (Role: 'student')
  ├─ /verify-otp (PublicOnlyRoute)                           │    │    ├─ /student/dashboard
  ├─ /sso/callback (LoginPage)                              │    │    ├─ /student/performance
  ├─ /unauthorized (403 UnauthorizedPage)                   │    │    ├─ /student/study
  └─ /404 (NotFoundPage)                                    │    │    ├─ /student/mock-exam
                                                            │    │    ├─ /student/mock-exam/results
                                                            │    │    ├─ /student/chatbot, /student/rag, /student/career
                                                            │    │    └─ /student/notifications, profile, settings
                                                            │    │
                                                            │    ├─ <TeacherRoute> (Role: 'teacher')
                                                            │    │    ├─ /teacher/dashboard
                                                            │    │    ├─ /teacher/students
                                                            │    │    ├─ /teacher/interventions
                                                            │    │    ├─ /teacher/reports
                                                            │    │    └─ /teacher/notifications, profile, settings
                                                            │    │
                                                            │    ├─ <AdminRoute> (Roles: 'admin', 'super_admin')
                                                            │    │    ├─ /admin/dashboard
                                                            │    │    ├─ /admin/academic
                                                            │    │    ├─ /admin/analytics
                                                            │    │    ├─ /admin/students, teachers, institution
                                                            │    │    └─ /admin/notifications, profile, settings
                                                            │    │
                                                            │    └─ Deep-Linking Resources
                                                            │         ├─ /documents/:documentId (Access controlled)
                                                            │         ├─ /reports/cohort/:offeringId (Faculty scoped)
                                                            │         └─ /reports/student/:studentId (Student/Faculty)
                                                            │
                                                            └─ Legacy Aliases & 404 Catch-All
                                                                 ├─ /dashboard → Role-based home redirect
                                                                 ├─ /library, /study, /performance, /testgen...
                                                                 └─ * → <NotFoundPage />
```

### Key Routing Subsystems
1. **Zero-Flicker Session Restoration (`AuthLoading` & `ProtectedRoute`)**:
   - `AuthContext` restores JWT from `sessionStorage` and fetches user profile via `/auth/me`.
   - `AuthLoading` renders a branded loading screen while `loading === true`, eliminating redirect flicker on browser reload (F5).
   - If unauthenticated, saves sanitized `returnTo` in query parameters (e.g. `/login?returnTo=/student/performance`).
2. **Open Redirect Defense-in-Depth (`sanitizeReturnTo`)**:
   - Strictly validates `returnTo` parameters: allows only relative paths starting with single `/`.
   - Rejects protocol-relative paths (`//malicious.com`), external schemes (`https:`, `javascript:`, `data:`), control characters, and backslash bypasses.
3. **Strict Client-Side Role Separation (`RoleGuard`)**:
   - Enforces frontend defense-in-depth: attempts to access cross-role portals (e.g. student navigating to `/admin/dashboard`) redirect to `/unauthorized` (403).
   - Backend APIs (`/api/v1/...`) remain authoritative for all data access and Phase 50 teacher-class-offering scoping.
4. **Enterprise SSO Callback & Ticket Cleansing**:
   - `/sso/callback` or `/login?sso_ticket=...` receives single-use opaque ticket.
   - Cleanses URL query immediately using `window.history.replaceState({}, document.title, window.location.pathname)` to prevent ticket replay or browser history leakage.
   - Zero tokens (JWT/access_token) ever placed into URLs.
5. **100% Backward Compatibility**:
   - Hash URLs like `#/student/dashboard` are automatically detected and migrated to clean HTML5 history paths on mount.
   - All existing pages retain their `onNav('...')` props, transparently routed through React Router's `navigate(resolveLegacyNav(...))`.
6. **SPA Server Fallback Requirements**:
   - **Development**: Vite automatically rewrites client routing requests to `index.html`.
   - **Production**: Web server (Nginx / Caddy / Cloudflare) must serve `index.html` for all non-file paths:
     ```nginx
     location / {
         try_files $uri $uri/ /index.html;
     }
     location /api/ {
         proxy_pass http://backend:8000;
     }
     ```

### Key Pages
| Page | Route | Access | Description |
|------|-------|--------|-------------|
| `LandingPage` | `/` | Public | Marketing page and platform entry point |
| `LoginPage` | `/login` | Public Only | Email/password & Enterprise SSO sign-in with safe `returnTo` |
| `RegisterPage` | `/register`, `/verify-otp` | Public Only | Student/Faculty registration with OTP verification |
| `StudentDashboardPage` | `/student/dashboard` | Student | Performance, classification, gaps, recommendations |
| `PerformancePage` | `/student/performance` | Student | Academic performance intelligence and USN profile |
| `LibraryPage` | `/student/study`, `/documents` | Student/Teacher | Access-controlled study documents and resource library |
| `TestGeneratorPage` | `/student/mock-exam` | Student | AI-driven VTU mock exam generator |
| `TestResultsPage` | `/student/mock-exam/results` | Student | Mock exam evaluation and performance review |
| `ChatbotPage` | `/student/chatbot` | Student | AI academic companion |
| `RAGPage` | `/student/rag` | Student | RAG knowledge retrieval and document Q&A |
| `CareerPage` | `/student/career` | Student | Career roadmap and industry skills |
| `TeacherDashboardPage` | `/teacher/dashboard` | Teacher | Cohort intelligence, class scoping, interventions, reports |
| `AdminDashboardPage` | `/admin/dashboard` | Admin | Academic structure, user provisioning, institution analytics |
| `NotificationCenterPage` | `/*/notifications` | Authenticated | Real-time WebSocket notifications & alert history |
| `ProfilePage` | `/*/profile` | Authenticated | User account and institutional credentials |
| `SettingsPage` | `/*/settings` | Authenticated | Academic preferences, theme, and accessibility |
| `UnauthorizedPage` | `/unauthorized` | Public/Auth | Branded 403 access restricted advisory |
| `NotFoundPage` | `/404`, `*` | Public/Auth | Branded 404 resource not found fallback |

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

---

## 16. Distributed Rate Limiting & Redis Security (Phase 46)

### Architecture
- **Distributed Store**: Redis sorted sets (`ZSET`) using timestamp scores for millisecond-accurate sliding-window enforcement across multiple backend nodes.
- **Automatic TTL Expiry**: Each key has an explicit TTL (`window_seconds + 5`), preventing memory accumulation in high-concurrency environments.
- **Graceful Fallback**: If Redis is offline or unreachable, the system automatically and transparently falls back to the thread-safe `InMemoryRateLimiter` without crashing or returning 500 errors.
- **Standard Headers**: Responses include `Retry-After`, `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset`.
- **Enforced Endpoints & Limits**:
  - `/auth/login`: 15 req/min
  - `/auth/register`: 10 req/min
  - `/auth/verify-otp`: 15 req/min
  - `/auth/resend-otp`: 5 req/min
  - `/rag/mock-exam`: 20 req/min
  - `TESTING` flag bypass continues to operate across test executions.

---

## 17. Real-Time Notification Infrastructure (Phase 47)

### Architecture
- **WebSocket Endpoint**: `/api/v1/notifications/ws?token=<jwt>`
- **Source of Truth**: PostgreSQL remains the primary, persistent source of truth. All notifications are committed to the relational database before real-time dispatch.
- **Connection Management**:
  - `NotificationConnectionManager` tracks active WebSocket connections per `user_id`.
  - Supports multiple tabs and devices per user with concurrent socket dispatch.
  - Safe disconnect handling and dead socket pruning.
- **Security & Isolation**:
  - Authenticated via JWT query parameter with verification of user status and institution.
  - Non-authenticated or expired connections are rejected with WebSocket close code `1008` (Policy Violation).
  - Strict user and institution isolation prevents any cross-user or cross-institution alert leakage.
- **Client Resilience**:
  - Reconnection with exponential backoff (1s to 16s with jitter).
  - Immediate `INITIAL_SYNC` of unread counts upon connection.
  - Automatic missed-notification synchronization against REST API upon reconnection.
  - Seamless fallback to REST polling if WebSockets are unavailable.

---

## 18. Advanced Analytics & Intervention Evidence (Phase 48)

### Motivation & Context
Resolves **Limitation #3** (*Analytics Data Dependency*) and **Limitation #4** (*Intervention Outcomes — Non-Causal*) from `docs/LIMITATIONS.md`.

### Architecture & Capabilities

#### 1. Deterministic Data Quality & Coverage Layer (`AnalyticsDataCoverage`)
- **Metadata Fields**: `total_students`, `students_with_evaluations`, `students_without_evaluations`, `evaluation_count`, `evaluation_coverage_percentage`, `data_completeness_status`, `analytics_confidence`, `time_span_days`, `minimum_sample_threshold`.
- **Zero-Division Safeguards**: Robust float arithmetic guarantees no division by zero when cohorts or institutions have 0 students or 0 evaluations.
- **Deterministic Confidence & Completeness Rules**:
  - `NO_DATA`: 0 evaluations or 0 students evaluated.
  - `INSUFFICIENT_DATA`: `< 3` students evaluated, `< 25%` coverage, or `< 3` total attempts.
  - `LIMITED_DATA`: `< 50%` coverage or `< 2.0` average attempts per evaluated student.
  - `SUFFICIENT_DATA`: `≥ 50%` coverage and `≥ 2.0` average attempts per evaluated student.
  - `HIGH_COVERAGE`: `≥ 80%` coverage and `≥ 3.0` average attempts per evaluated student.
- All analytics overview, performance, learning needs, and intervention endpoints return this coverage metadata.

#### 2. Longitudinal Cohort Progression (`CohortLongitudinalPoint`)
- **Time-Aware Aggregation**: Groups evaluations into calendar-month buckets (e.g., `YYYY-MM`), computing `evaluation_count`, `active_students`, `average_score`, `min_score`, `max_score`, and score trajectory change.
- **Trend Line Safeguard**: Requires at least **2 distinct calendar periods** with evaluation data to produce a longitudinal series. If `< 2` periods exist, the system returns an empty series with `longitudinal_status="INSUFFICIENT_DATA"` and an explicit explanation to prevent misleading single-point trend lines.

#### 3. Evidence-Aware Intervention Outcomes (`InterventionOutcomeItem`)
- **Baseline vs. Follow-up Tracking**:
  - `baseline_evaluations_count`: Evaluations recorded on or before the intervention date.
  - `followup_evaluations_count`: Evaluations recorded strictly after the intervention date.
  - `days_between_baseline_and_followup`: Elapsed duration between the latest baseline and earliest follow-up attempt.
  - `percentage_point_delta`: Explicit signed change in percentage points (e.g., `+12.5%`).
  - `evidence_quality`: Categorized as `HIGH` (≥2 baseline, ≥2 follow-up), `MODERATE` (≥1 baseline, ≥1 follow-up), or `INSUFFICIENT_DATA`.
- **Comparative Non-Target Topic Reference**: Computes `comparison_non_target_delta` tracking student progression on unaffected topics during the same evaluation window without claiming a formal "control group".

#### 4. Mandatory Non-Causal Framing & Safeguards
- Strictly observational language enforced across all backend schemas, API responses, and frontend UI banners.
- Standard disclaimer: `"Observed change following intervention — observational; does not establish causation"`.
- Explicit documentation that external factors (concurrent coursework, self-study, exam difficulty variation) may contribute to observed score variations.

---

## 19. Professional Academic PDF Reporting (Phase 49)

### Motivation & Context
Resolves **Limitation #5** (*PDF Report Generation*) from `docs/LIMITATIONS.md`. Academic reports were previously available solely as structured JSON and downloadable JSON files. Phase 49 introduces native, styled, production-grade PDF reporting while fully preserving all existing JSON capabilities.

### Architecture & Service Layer (`pdf_report_service.py`)

#### 1. In-Memory Generation & Zero Disk Clutter
- PDFs are generated strictly in-memory via `io.BytesIO` using ReportLab 4.2.5.
- Responses stream directly to authorized clients as `Response(content=pdf_bytes, media_type="application/pdf")`.
- No temporary PDF files are created or persisted on disk, eliminating path traversal risks and filesystem clutter.

#### 2. Re-use of Phase 40 & Phase 48 Intelligence
- The PDF generator consumes existing structured Pydantic models (`StudentAcademicReportResponse`, `CohortAcademicReportResponse`).
- Zero business logic duplication: analytics, competency mastery, learner diagnostics, gap detection, recommendations, and intervention metrics are re-used directly without re-querying the database.

#### 3. Two-Pass Dynamic Numbering (`NumberedCanvas`)
- Implements ReportLab's two-pass canvas pattern to determine total page count dynamically.
- Draws uniform running footers (`"Page X of Y"` alongside confidentiality and platform stamps) and running headers on subsequent pages without margin clipping.

#### 4. Design Hierarchy & Visual Layout
- **Brand System**: Dark Navy (`#0F172A`), Primary Slate (`#1E293B`), Indigo Accent (`#4338CA`), Light Slate backgrounds (`#F8FAFC`, `#F1F5F9`), and calibrated status colors (Emerald, Amber, Red).
- **Report Elements**:
  - **Header Block**: Logo, Institution Name, Report Type, Generation Timestamp, and Evidence Sufficiency badge.
  - **Student Academic Identity**: Key-value grid of student USN, department, semester, section, and academic year.
  - **Performance Summary & Classification**: KPI metric cards (Overall Mastery, Recent Velocity, Trend, Evaluation Count) and diagnostic classification banners.
  - **Topic Mastery Breakdown**: Tabular overview of curriculum topics, attempts, average scores, and status badges.
  - **Learning Profile & Diagnosed Gaps**: Prioritized gaps with severity tags, pedagogical diagnosis, and targeted remediation.
  - **Personalized Recommendations**: Prescribed directives and study resources.
  - **Faculty Interventions Dossier**: Chronological log of faculty interventions and statuses.
  - **Intervention Outcomes & Evidence Quality**: Pre/post evaluation counts, percentage-point deltas, and Phase 48 evidence quality tiers (`HIGH`, `MODERATE`, `LIMITED`, `INSUFFICIENT`).
  - **Cohort Intelligence**: Total enrolled, evaluated count, coverage %, learner distribution table, trajectory breakdown, prevalent gaps, cohort intervention summary, attention roster, and enrichment roster.

#### 5. Mandatory Observational Non-Causal Safeguards
- Highlighted callout box on every generated student and cohort PDF:
  > *"Observed score and performance changes following faculty interventions represent observational comparisons and do not establish causation. External factors such as curriculum progression, student self-study, and unmeasured academic variables are not controlled in observational pre/post metrics."*
- Strictly prevents misleading causal claims (e.g. "intervention caused improvement").

#### 6. Endpoints Added
- `GET /api/v1/teacher/students/{student_id}/academic-report/pdf`
- `GET /api/v1/teacher/reports/cohort/pdf`

---

### Phase 50: Teacher-Class-Subject Assignment & Granular Academic Access Control

#### 1. Overview & Problem Addressed
Previously (Known Limitation #6), faculty members had institution-wide visibility over all students registered in their college. Phase 50 establishes a **normalized academic organizational structure** and enforces **granular, assignment-scoped academic access control**. Faculty members now only have access to students actively enrolled in class offerings assigned to them.

#### 2. Normalized Academic Domain Models (`backend/app/database/models/academic_assignment.py`)
```
Institution (Multi-tenant isolation)
  └── Department (e.g. CSE, ECE)
       └── Academic Year (e.g. 2025-2026)
            └── Academic Semester (Sem 1 to 8)
                 └── Academic Section (e.g. Section A, Section B)
                      ├── Subject (e.g. 21CS51 - Database Systems)
                      └── Class Offering (Dept + Year + Sem + Section + Subject)
                           ├── Student Enrollment (Student User ↔ Class Offering)
                           └── Teacher Assignment (Teacher User ↔ Class Offering)
```

- **`Department`**: Belongs to an institution; uniquely identified by `code` within `college_id`.
- **`AcademicYear`**: Defines calendar/academic cycles (`name`, `start_date`, `end_date`).
- **`AcademicSemester`**: Represents academic term (`semester_number` 1-8).
- **`AcademicSection`**: Section identifier tied to department and institution (e.g., Section "A", "B").
- **`Subject`**: Course module tied to optional department and semester number.
- **`ClassOffering`**: Central nexus binding Department, Academic Year, Semester, Section, Subject, and Institution.
- **`StudentEnrollment`**: M:N mapping of Student User to Class Offering with lifecycle status (`ACTIVE`, `COMPLETED`, `DROPPED`). Composite unique constraint on `(offering_id, student_id)`.
- **`TeacherAssignment`**: M:N mapping of Teacher User to Class Offering with `role_description` (`Primary Faculty`, `Lab Faculty`). Composite unique constraint on `(offering_id, teacher_id)`.

#### 3. Granular Authorization Pipeline (`backend/app/api/academic/assignment_service.py`)
Access to student records, dossiers, performance metrics, diagnosed learning gaps, recommendations, faculty interventions, and academic reports (JSON & PDF) is strictly gated by `verify_teacher_student_access(db, current_user, student_user_id, student_college_id)`:
1. **Super Admin**: Global access across all institutions.
2. **Student**: Self-access only; accessing another student's record returns `403 Forbidden`.
3. **Cross-Institution**: Accessing a student from another college returns `403 Forbidden`.
4. **College Admin**: Access granted for all students within their own college.
5. **Teacher**: Must be actively assigned to at least one class offering in which the student is actively enrolled. If not enrolled in any of the teacher's assigned classes, the request is immediately rejected with `403 Forbidden`.

#### 4. Anti-N+1 Indexed Join Optimization
To prevent performance degradation with large student cohorts, scoping queries execute single indexed join queries leveraging composite indexes:
- `idx_teacher_assignments_lookup`: `(college_id, teacher_id, is_active)`
- `idx_student_enrollments_lookup`: `(college_id, student_id, is_active)`
- `idx_class_offerings_composite`: `(college_id, department_id, academic_year_id, semester_id, section_id, subject_id)`

#### 5. Endpoints Added & Secured
- **Teacher Endpoints**:
  - `GET /api/v1/teacher/assignments`: Returns active offerings assigned to the teacher with enrolled student counts.
  - `GET /api/v1/teacher/students?offering_id={id}`: Filterable student directory strictly scoped to assigned offerings.
  - Gated student endpoints: `/teacher/students/{id}`, `/teacher/students/{id}/interventions`, `/teacher/students/{id}/academic-report`, `/teacher/students/{id}/academic-report/pdf` (return `403 Forbidden` if unassigned).
- **Admin Academic REST API**:
  - `/api/v1/admin/academic/departments` (GET, POST, PUT)
  - `/api/v1/admin/academic/years` (GET, POST, PUT)
  - `/api/v1/admin/academic/semesters` (GET, POST, PUT)
  - `/api/v1/admin/academic/sections` (GET, POST, PUT)
  - `/api/v1/admin/academic/subjects` (GET, POST, PUT)
  - `/api/v1/admin/academic/offerings` (GET, POST, PUT)
  - `/api/v1/admin/academic/enrollments` & `/bulk` (GET, POST, PUT)
  - `/api/v1/admin/academic/teacher-assignments` (GET, POST, PUT)

#### 6. Frontend Integrations
- **Teacher Dashboard**: Added "My Teaching Assignments" scope selector card with active assignment badges and dynamic offering filtering.
- **Admin Dashboard**: Added "Academic Structure & Assignments" tab with 4 sub-views:
  1. Class Offerings & Faculty Assignments (offerings table, assign faculty modal, enroll student modal).
  2. Student Course Enrollments (roster table, status badges, enrollment modal).
  3. Departments & Subjects (department and course catalog tables with creation modals).
  4. Sections & Semesters (section and academic cycle managers with creation modals).

---

## 11. Enterprise Authentication & SSO Architecture (Phase 51)

EDU-VISION Phase 51 implements enterprise Single-Sign-On (SSO) via OpenID Connect (OIDC) Authorization Code Flow, addressing Known Limitation #7 while preserving local email/password + OTP verification.

```
                    EDU-VISION Platform
                            │
            ┌───────────────┴───────────────┐
            │                               │
    Local Authentication             Enterprise SSO
            │                               │
     Email + Password                     OIDC
     OTP Verification                   OAuth 2.0
            │                               │
            └───────────────┬───────────────┘
                            ▼
                  Unified Identity Layer
              (Crypto Verification + Lifecycle)
                            │
                            ▼
                   EDU-VISION JWT Session
                            │
                            ▼
              Authoritative RBAC & Scoping
           (Phase 30 Tenant + Phase 50 Classes)
```

### 1. Architectural Principles
1. **Identity Authentication vs. Authorization Separation**: The external Identity Provider (Google Workspace, Microsoft Entra ID / Azure AD, or generic OIDC IdP) authenticates user identity only. The local EDU-VISION layer remains strictly authoritative for role permissions, institution assignment, account lifecycle, and Phase 50 academic class-offering scoping. External claims (such as `role='admin'` or arbitrary tenant IDs) are strictly forbidden from escalating privileges.
2. **Cryptographic Validation**: External ID tokens are parsed and cryptographically validated against provider JWKS keys using RS256. Issuer, audience, expiration time, and anti-replay `nonce` parameters are strictly enforced.
3. **Normalized Identity Mapping**: Identities are linked in the `external_identities` table using a composite unique constraint on `(issuer, subject)` and `(provider, subject)`. Users are never merged based solely on unverified emails.
4. **Zero Tokens in Browser URLs**: When the external provider redirects back to the backend callback endpoint (`GET /api/v1/auth/sso/{provider}/callback`), the server generates an opaque, single-use, 60-second ticket (`sso_ticket`) and redirects to `/#/login?sso_ticket=...`. The frontend exchanges the ticket backchannel via `POST /api/v1/auth/sso/ticket/exchange` for the session JWT. Zero tokens or secrets ever appear in browser query parameters or history.

### 2. Identity Provider Abstraction
The system utilizes a vendor-neutral provider abstraction:
- **`IdentityProvider` (ABC)**: Abstract interface defining `provider_id`, `name`, `get_authorization_url()`, `exchange_code()`, and `validate_id_token()`.
- **`OIDCIdentityProvider`**: Full OIDC implementation featuring `.well-known/openid-configuration` auto-discovery, live or cached JWKS key management, authorization code exchange, and cryptographic ID token validation.
- **Provider Registry**: Thread-safe registry (`app.api.auth.sso.registry`) allowing dynamic registration of providers (Google, Microsoft, OIDC).

### 3. State & Ticket Store (`app.api.auth.sso.state_store`)
- **Anti-CSRF State**: Cryptographically random 32-byte URL-safe state tokens stored with a 10-minute TTL. Stores associated `provider_id`, `nonce`, `code_verifier`, and `redirect_uri`. Consumed atomically on callback (single-use).
- **Anti-Replay Nonce**: 24-byte random nonce embedded in the authorization request and verified against the ID token `nonce` claim.
- **PKCE**: Generates RFC 7636 code verifiers and S256 code challenges for authorization requests.
- **Storage Engine**: Backed by distributed Redis with automatic TTL expiry; gracefully falls back to thread-safe memory storage if Redis is offline.

### 4. Database Schema: `ExternalIdentity`
Mapped in `app/database/models/external_identity.py` and managed via Alembic migration `ef56ab78cd90`:
- `id`: UUID primary key.
- `user_id`: Foreign key referencing `users.id` (`ondelete="CASCADE"`).
- `provider`: Provider identifier (e.g., `google`, `microsoft`, `oidc`).
- `issuer`: Cryptographically validated OIDC issuer URL (`iss` claim).
- `subject`: Stable external subject identifier (`sub` claim).
- `email_at_link_time`: External provider email recorded at initial link.
- `last_login_at`: Timestamp of latest successful SSO authentication.
- **Constraints & Indexes**:
  - `uq_external_identities_issuer_subject`: `UNIQUE (issuer, subject)`
  - `uq_external_identities_provider_subject`: `UNIQUE (provider, subject)`
  - `ix_external_identities_user_id`: Index on `user_id`
  - `ix_external_identities_issuer_subject`: Composite index on `(issuer, subject)`

### 5. API Endpoints
- `GET /api/v1/auth/sso/providers`: Public endpoint listing active SSO providers (zero secrets exposed).
- `GET /api/v1/auth/sso/{provider}/authorize`: Initiates SSO flow, generates state/nonce/PKCE, and returns the IdP authorization URL.
- `POST /api/v1/auth/sso/{provider}/callback`: Direct API code exchange endpoint.
- `GET /api/v1/auth/sso/{provider}/callback`: Browser redirect callback handling code from IdP, generating single-use session ticket, and redirecting frontend.
- `POST /api/v1/auth/sso/ticket/exchange`: Atomically consumes single-use ticket and issues the EDU-VISION JWT session.

### 6. Account Lifecycle & Security Gates
During SSO callback processing, `authenticate_or_provision_sso_user()` enforces:
1. **Account Status Check**:
   - `SUSPENDED`: Login rejected with `403 Forbidden`.
   - `DEACTIVATED`: Login rejected with `403 Forbidden`.
   - `PENDING`: Login rejected with `403 Forbidden` awaiting admin approval.
   - `ACTIVE`: Access granted and session issued.
2. **Multi-Tenant College Isolation**: If an expected institution is configured, incoming SSO accounts are validated against the college affiliation. Cross-college authentication attempts are rejected with `403 Forbidden`.
---

## 12. Production File & Vector Storage Infrastructure (Phase 52)

Phase 52 decouples EDU-VISION from local disk and single-instance file constraints through clean storage abstractions, enabling horizontal scalability and production deployment while preserving full offline local development.

```
                    EDU-VISION
                         │
          ┌──────────────┴──────────────┐
          ▼                             ▼
   Object/File Storage            Vector Storage
    (FileStorage ABC)           (BaseVectorStore ABC)
          │                             │
    ┌─────┴─────┐                 ┌─────┴─────┐
    ▼           ▼                 ▼           ▼
LocalFile   S3FileStorage    ChromaStore   PGVectorStore
 Storage   (AWS/MinIO/Spaces)  (Local)   (PostgreSQL 16 +
                                           pgvector 0.8)
          │                             │
    PDF / Images                  Embeddings
    Diagrams / Figures            Chunk Metadata
          │                             │
          └──────────────┬──────────────┘
                         ▼
                  Document Metadata
                (PostgreSQL Authority)
                         │
                         ▼
                 RAG Retrieval Layer
                         │
                         ▼
               Authorization Filter
             (Phase 30 Tenant + Phase 32 Scope)
                         │
                         ▼
                  Grounded Answer
```

### 1. FileStorage Abstraction (`app/core/storage/`)
- **`FileStorage` (ABC)**: Vendor-neutral interface defining `put()`, `get()`, `open_stream()`, `exists()`, `delete()`, `delete_prefix()`, `get_metadata()`, `generate_signed_url()`, and `copy()`.
- **`LocalFileStorage`**: Default provider rooted at `settings.UPLOAD_DIR`. Implements atomic writes via temporary files and strict path containment guards (`relative_to`) to prevent path traversal.
- **`S3FileStorage`**: Production object storage provider utilizing `boto3` client. Compatible with AWS S3, MinIO, Wasabi, and DigitalOcean Spaces. Generates short-lived pre-signed URLs and supports chunk-based streaming.
- **Deterministic Multi-Tenant Keys (`app/core/storage/keys.py`)**:
  - Documents: `institutions/{college_id}/documents/{document_id}/original.pdf`
  - Figures: `institutions/{college_id}/documents/{document_id}/figures/{figure_name}`
  - Artifacts: `institutions/{college_id}/documents/{document_id}/artifacts/{artifact_name}`
  - All keys strictly disallow directory traversal sequences (`..`), leading slashes, null bytes (`\0`, `%00`), and dangerous control characters.

### 2. VectorStore Abstraction (`app/ai/vector_store/`)
- **`BaseVectorStore` (ABC)**: Abstract interface specifying `add_documents()`, `similarity_search()`, `upsert()`, `query()`, `delete()`, `delete_document()`, `delete_by_document()`, `count()`, `health_check()`, and `delete_collection()`.
- **`ChromaVectorStore`**: Preserved default provider backed by ChromaDB `PersistentClient` at `data/chroma`. Maintains 100% backward compatibility for local development, offline deployment, and fast hermetic tests.
- **`PGVectorStore`**: Production relational vector store backed by PostgreSQL 16 and the `pgvector` 0.8.0 extension. Chunks are stored in the `document_chunks` table with 384-dimensional dense vectors (`Vector(384)`), queried via cosine distance operator (`<=>`).
- **Unified `VectorStore` Facade**: Backward-compatible façade that dynamically delegates to the configured backend (`settings.VECTOR_STORE_BACKEND`).

### 3. Database Schema: `DocumentChunk` & `Document` Metadata
- **`document_chunks` Table** (Alembic migration `a1b2c3d4e5f6`):
  - `id`: Deterministic SHA-256 chunk hash primary key (`String(64)`).
  - `document_id`: Foreign key to `documents.id` with `ON DELETE CASCADE`.
  - `college_id`: Foreign key to `institutions.id` with `ON DELETE SET NULL`.
  - `chunk_index`: Integer zero-based chunk index.
  - `content`: Extracted text content (`Text`).
  - `embedding`: Dense vector embedding (`Vector(384)`).
  - `metadata_json`: Serialized JSON metadata (source, page, subject, branch, semester, module).
  - Indexes: `ix_document_chunks_document_id`, `ix_document_chunks_college_id`.
- **`Document` Table Updates**:
  - `storage_backend`: Active backend string (`local` or `s3`).
  - `storage_key`: Safe relative storage key.
  - `checksum`: SHA-256 integrity checksum.
  - `storage_status`: Lifecycle status (`STORED`, `MIGRATED`, `FAILED`).
  - `processing_status`: AI processing status (`PENDING`, `PROCESSING`, `READY`, `FAILED`).

### 4. Migration & Administrative Tooling
- **`FileMigrationService` (`app/core/storage/migration.py`)**: Idempotent and resumable file migration from legacy local disk to object storage. Verifies local existence, validates SHA-256 checksums, transfers binaries, migrates associated diagrams, updates DB metadata, and supports non-destructive `--dry-run`.
- **`VectorMigrationService` (`app/ai/vector_store/migration.py`)**: Migrates existing vectors from ChromaDB collections into PostgreSQL `document_chunks` without downtime.
- **`ReindexService` (`app/ai/vector_store/reindexer.py`)**: CLI and programmatic utility (`python -m app.ai.vector_store.reindexer --document-id <id> / --all`) to rebuild text chunks and vector embeddings from source PDFs.

### 5. Multi-Instance Architecture
In production clusters (e.g. Instances A, B, C):
- Shared PostgreSQL stores authoritative document metadata, RBAC access scopes, and pgvector embeddings.
- Shared S3/MinIO bucket stores PDF binaries and textbook diagram images.
- Shared Redis cluster manages distributed rate limiting and WebSocket messaging.
- Zero local disk state dependencies between running web nodes.

---

## 13. Professional Frontend Routing Architecture (Phase 53)

Phase 53 transitions EDU-VISION from legacy hash/state-machine routing to a declarative, centralized React Router v7 architecture supporting full HTML5 browser history, deep linking, role guards, zero-flicker auth state restoration, and enterprise SSO security.

### 1. Route Hierarchy & Configuration (`frontend/src/router/routes.ts`)
- **Public & Auth Routes**: `/` (Landing), `/login` (Sign In), `/register` (Registration), `/verify-otp` (OTP verification), `/unauthorized` (403), `/404` (Not Found), `/sso/callback` (SSO handler).
- **Student Routes**: `/student/dashboard`, `/student/performance`, `/student/study`, `/student/mock-exam`, `/student/mock-results`, `/student/chatbot`, `/student/rag`, `/student/career`, `/student/notifications`, `/student/profile`, `/student/settings`.
- **Teacher Routes**: `/teacher/dashboard`, `/teacher/students`, `/teacher/interventions`, `/teacher/reports`, `/teacher/notifications`, `/teacher/profile`, `/teacher/settings`.
- **Admin Routes**: `/admin/dashboard`, `/admin/academic`, `/admin/analytics`, `/admin/students`, `/admin/teachers`, `/admin/institution`, `/admin/notifications`, `/admin/profile`, `/admin/settings`.
- **Deep-Linked Resource Routes**: `/documents/:documentId`, `/reports/cohort/:offeringId`, `/reports/student/:studentId`.

### 2. Guard Strategy & Security Architecture (`frontend/src/router/guards.tsx`)
- **`ProtectedRoute`**: Blocks unauthenticated access, preserves target path in sanitized `returnTo` parameter.
- **`StudentRoute`, `TeacherRoute`, `AdminRoute`**: Enforce strict client-side role barriers while backend remains authoritative. Unauthorized cross-role transitions route to `/unauthorized` (403).
- **`PublicOnlyRoute`**: Prevents authenticated users from seeing `/login` or `/register`, redirecting to their canonical role dashboard.
- **Open Redirect Defense**: Sanitizes all `returnTo` inputs against protocol-relative URLs (`//`), external schemes (`javascript:`, `http:`, `https:`), and control characters.
- **SSO Security**: Consumes opaque `sso_ticket` and immediately cleanses browser history via `window.history.replaceState`. Tokens are never placed in URLs.

---

## 14. Internationalization (i18n) & Localization Architecture (Phase 54)

Phase 54 introduces a production-ready, scalable frontend internationalization and localization foundation. It establishes English (`en`) as the canonical fallback language while introducing Kannada (`kn`) as a fully supported first-class localized language.

```
                    EDU-VISION
                         │
                  I18n Provider
                         │
             ┌───────────┴───────────┐
             ▼                       ▼
        Translation             Locale State
          Catalog                 / Settings
             │                       │
       ┌─────┴─────┐                 │
       ▼           ▼                 ▼
    English      Kannada          Language
    (en)           (kn)            Selector
       │           │
       └─────┬─────┘
             ▼
       Existing UI
```

### 1. Core Architecture & Libraries (`frontend/src/i18n/`)
- **Library Selection**: `i18next` (^26.4.2) + `react-i18next` (^17.0.15) — industry-standard, zero-dependency conflict with React 19, zero unnecessary framework changes.
- **Catalog Namespaces (`frontend/src/i18n/locales/{en,kn}/`)**:
  - `common.json`: Core UI verbs, buttons, loading states, confidence badges, plural student counters.
  - `navigation.json`: Sidebar links, document titles, topbar navigation, breadcrumbs.
  - `auth.json`: Login, registration, OTP verification, SSO labels, account status messages.
  - `student.json`: Dashboard KPIs, study library, learning gaps, adaptive recommendations.
  - `teacher.json`: Faculty dashboard, cohorts, at-risk rosters, intervention centers, reports.
  - `admin.json`: Institution governance, academic structure, class offerings, faculty assignments.
  - `notifications.json`: Academic alerts, unread counters, mark as read, empty states.
  - `errors.json`: User-facing error mappings, 404 Not Found, 403 Access Restricted, session warnings.
- **Zero-Flicker Initialization**: Bundled catalogs ensure instantaneous page loads without runtime network waterfall latency.

### 2. Locale Resolution & Fallback Precedence
1. Explicit user selection via Language Selector.
2. Persisted preference in `localStorage` (`edu_vision_language` and `edu_vision_user_settings`).
3. Browser preference (`navigator.language`).
4. Canonical fallback to English (`en`).
- If any individual key is missing in a localized catalog (e.g. Kannada), the translation engine safely falls back to English without ever displaying `undefined` or `missing.key`.

### 3. URL & Routing Preservation
- **Clean URLs**: Language selection does NOT alter route paths (e.g. `/student/dashboard` remains canonical). No `/en/` or `/kn/` prefixes are introduced.
- **Browser History**: Deep links, role guards, backward-compatible hash migrations, and bookmarking remain 100% stable.

### 4. Language Selector Component (`frontend/src/components/LanguageSelector.tsx`)
- **Two Flexible Variants**:
  - `compact`: Clean pill selector in the topbar header with dropdown menu.
  - `card`: Rich interactive selection cards in Settings > Appearance tab.
- **Reactive Updates**: Switching language immediately updates the DOM (`document.documentElement.lang` and `dir`), dispatches custom `languagechange` events for dynamic title re-rendering, and updates all mounted components without requiring a full page refresh.

### 5. Formatting & Typography
- **Locale-Aware Formatters (`frontend/src/i18n/formatters.ts`)**:
  - `formatDate()`, `formatTime()`: Native `Intl.DateTimeFormat` for `en-IN` and `kn-IN`.
  - `formatNumber()`, `formatPercentage()`: Preserves exact mathematical percentages (e.g. 78.5% remains 78.5%).
- **Kannada Unicode Font Stack**: Imports Google Font `Noto Sans Kannada` and configures robust system fallbacks (`Nirmala UI`, `Tunga`, `Kedage`) ensuring zero tofu or glyph corruption.
- **Text Direction Foundation**: Exposes `getDirection(locale)` (`ltr` for `en` and `kn`) preparing the platform for future RTL languages without unnecessary CSS bloat.

### 6. AI Content & Backend Security Boundaries
- **Academic AI / RAG Boundary**: AI-generated responses, vector retrieval, embeddings, exam question generation, and pedagogical classification remain in their canonical source language (English). Phase 54 localizes the surrounding UI experience.
- **Backend Authorization & Security**: Backend RBAC, Phase 50/50.1 teacher-class-subject scoping, and Phase 51 SSO security remain authoritative and completely untouched.





