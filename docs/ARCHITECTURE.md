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




