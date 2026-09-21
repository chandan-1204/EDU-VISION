# EDU-VISION — Final Demonstration Checklist

> Practical step-by-step demonstration guide for the complete EDU-VISION platform.
> Each section lists the **action to perform** and the **expected result**.

---

## A. Authentication

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Navigate to `/register` | Registration form with fields: full name, email, password, role selector, institution selector, USN (student), branch/semester/section |
| 2 | Register a new student account | 201 Created, user record stored, OTP email dispatched |
| 3 | Submit OTP verification via `/auth/verify-otp` | Account status transitions to ACTIVE, success message returned |
| 4 | Login via `/auth/login` with email + password | JWT access token returned in `TokenResponse` |
| 5 | Call `GET /auth/me` with Bearer token | Authenticated user profile returned (role, college, status) |
| 6 | Attempt login with wrong password | 401 Unauthorized, no credential leakage |
| 7 | Attempt access to protected route without token | 401 Unauthorized |

---

## B. Student Dashboard

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Login as student, navigate to dashboard | `StudentDashboardPage` renders with performance profile, classification, gaps, recommendations |
| 2 | View Performance Intelligence tab | Overall score, recent score, trend, topic breakdowns displayed |
| 3 | View Learner Classification tab | Classification label (DEVELOPING, GOOD, etc.) with confidence and explanation |
| 4 | View Learning Gaps tab | Prioritized gaps (Concept, Answer Writing, Scheme Alignment, etc.) with severity |
| 5 | View Recommendations tab | Personalized study actions, textbook references, practice questions |
| 6 | View Notifications bell | Unread count badge, notification list with severity indicators |

---

## C. RAG Learning

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Navigate to RAG page | Document list visible, question input available |
| 2 | Upload a PDF document via `/rag/upload` | Document indexed, vector embeddings created, metadata stored |
| 3 | Ask a question via `/rag/ask` | AI-generated answer with source citations, scheme marks analysis |
| 4 | Ask a chat-style question via `/rag/chat` | Conversational response with relevant context retrieval |

---

## D. Mock Exam

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Generate mock exam via `/rag/mock-exam` | Question set generated from uploaded curriculum documents |
| 2 | Generate full mock exam via `/rag/full-mock-exam` | Complete exam paper with mark allocations |
| 3 | Submit answers for evaluation | Student answers evaluated against marking scheme |
| 4 | View test results | Scores, feedback, topic-level performance breakdown |

---

## E. Performance Intelligence

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Call `GET /students/me/performance-profile` | Null-safe metrics: overall score, recent score, improvement trend, topic breakdowns |
| 2 | Verify after multiple evaluations | Scores update incrementally, trend reflects improvement/decline |
| 3 | Verify with zero evaluations | All metrics return `null` (not `0`), data_sufficiency = `insufficient` |

---

## F. Learning Gaps

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Call `GET /students/me/learning-gaps` | Diagnosed gaps: type, severity, confidence, deficit score, evidence |
| 2 | Verify prioritization | Gaps sorted by severity → confidence → deficit_score descending |
| 3 | Verify with insufficient data | Empty gap list with appropriate messaging |

---

## G. Personalized Recommendations

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Call `GET /students/me/recommendations` | Actionable recommendations per diagnosed gap |
| 2 | Verify recommendation structure | Study steps, authorized resource references, practice question types |
| 3 | Call `GET /students/me/recommendations/{id}` | Single recommendation detail with IDOR protection |

---

## H. Teacher Dashboard

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Login as teacher | `TeacherDashboardPage` renders with institution-scoped intelligence |
| 2 | View dashboard summary via `GET /teacher/dashboard/summary` | Classification distribution, gap counts, attention/enrichment cohorts |
| 3 | List institution students with filters | Paginated, filterable student list (branch, semester, section, classification) |
| 4 | View student 360° detail via `GET /teacher/students/{id}` | Performance, classification, gaps, recommendations, progress |

---

## I. Faculty Intervention

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | View cohort interventions via `GET /teacher/interventions` | Prioritized intervention list with severity and recommended actions |
| 2 | Create intervention via `POST /teacher/students/{id}/interventions` | 201 Created, intervention record with RECOMMENDED status |
| 3 | Update intervention status via `PATCH /teacher/interventions/{id}` | Status transitions: RECOMMENDED → ACKNOWLEDGED → IN_PROGRESS → COMPLETED |
| 4 | Add faculty notes | Notes persisted with intervention record |
| 5 | Attempt duplicate active intervention | 409 Conflict, duplicate prevention enforced |

---

## J. Intervention Outcome

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | View student outcomes via `GET /teacher/students/{id}/intervention-outcomes` | Baseline/follow-up scores and attempt counts, elapsed days, percentage-point delta, evidence quality (`HIGH`/`MODERATE`/`INSUFFICIENT_DATA`), non-target comparative delta, and non-causal disclaimer |
| 2 | View tracking KPIs via `GET /teacher/interventions/tracking-kpis` | Active, completed, improved, follow-up counts, and observational disclaimer |
| 3 | View intervention history with filters | Institution-scoped, filterable, paginated history |

---

## K. Academic Report

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Generate student report via `GET /teacher/students/{id}/academic-report` | 360° report: performance + classification + gaps + recommendations + interventions |
| 2 | Generate cohort report via `GET /teacher/reports/cohort` | Institution-scoped aggregate report with filters |
| 3 | Export student report via `GET /teacher/students/{id}/academic-report/export` | Downloadable JSON with Content-Disposition header |
| 4 | Export cohort report via `GET /teacher/reports/cohort/export` | Downloadable JSON with safe filename |

---

## L. Notifications

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | List notifications via `GET /notifications` | User-scoped, paginated, filterable by type/severity |
| 2 | Get unread count via `GET /notifications/unread-count` | Numeric unread count |
| 3 | Mark single notification read via `PATCH /notifications/{id}/read` | Notification `is_read` updated, ownership enforced |
| 4 | Mark all read via `PATCH /notifications/read-all` | All unread → read, count returned |
| 5 | Attempt cross-user notification access | 403/404, ownership strictly enforced |

---

## M. Admin Dashboard

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Login as admin | `AdminDashboardPage` renders with institution management |
| 2 | List institutions via `GET /admin/institutions` | Institution-scoped list with student/teacher counts |
| 3 | List/filter users via `GET /admin/users` | Paginated, filterable by role/status/branch/semester |
| 4 | List/filter students via `GET /admin/students` | Academic filters applied, institution-scoped |
| 5 | List/filter teachers via `GET /admin/teachers` | Department filters, institution-scoped |
| 6 | View academic overview via `GET /admin/academic-overview` | Branches, semesters, sections, counts |
| 7 | Provision student/teacher via `POST /admin/provision/*` | 201 Created, INVITED status, institution-bound |
| 8 | Update user status via `PATCH /admin/users/{id}/status` | Lifecycle status updated |

---

## N. Institution Analytics

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | View analytics overview via `GET /admin/analytics/overview` | Student count, evaluation count, classification distribution, gap summary, and `data_coverage` banner |
| 2 | View performance analytics via `GET /admin/analytics/performance` | Score bands, trajectory breakdowns, department comparisons, and longitudinal cohort progression table |
| 3 | View learning needs analytics via `GET /admin/analytics/learning-needs` | Gap type frequencies, severity distribution, coverage metrics |
| 4 | View intervention analytics via `GET /admin/analytics/interventions` | Intervention lifecycle counts, outcome observations, non-causal disclaimer |
| 5 | View academic activity via `GET /admin/analytics/activity` | Volume metrics: evaluations, interventions, recommendations |

---

## O. Security Demonstration

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Attempt student accessing teacher endpoint | 403 Forbidden |
| 2 | Attempt student accessing admin endpoint | 403 Forbidden |
| 3 | Attempt teacher accessing admin analytics | 403 Forbidden |
| 4 | Attempt cross-college teacher access | 403 Forbidden |
| 5 | Attempt cross-college admin access | 403 Forbidden |
| 6 | Attempt notification ownership violation | 403/404 |
| 7 | Verify security headers on any response | X-Content-Type-Options, X-Frame-Options, Referrer-Policy present |
| 8 | Verify 500 error masking | Internal errors return generic message, no stack trace |
| 9 | Verify health probe `GET /health` | 200, `{"status": "healthy"}` |
| 10 | Verify readiness probe `GET /ready` | 200 `{"status": "ready"}` or 503 `{"status": "not_ready"}` |

---

## P. Real-Time Notifications & Rate Limiting (Phases 46 & 47)

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Connect to `/api/v1/notifications/ws?token=<jwt>` | WebSocket accepted, immediate `INITIAL_SYNC` unread count sent |
| 2 | Connect with invalid/expired token | Connection closed with policy violation code `1008` |
| 3 | Create notification while user connected | Real-time push payload delivered instantly to connected socket |
| 4 | Disconnect and reconnect | Automatic REST synchronization fetches any missed notifications |
| 5 | Trigger rate limit on `/auth/login` (exceed 15 req/min) | 429 Too Many Requests with `Retry-After` and `X-RateLimit-*` headers |
| 6 | Simulate Redis outage | Transparent fallback to in-memory sliding window, no server error |

---

## Q. Advanced Analytics & Evidence Quality (Phase 48)

| # | Action | Expected Result |
|---|--------|-----------------|
| 1 | Query analytics for cohort with 0 evaluations | Status `NO_DATA`, confidence `LOW`, zero division handled gracefully |
| 2 | Query analytics for sparse cohort (< 3 students, < 25%) | Status `INSUFFICIENT_DATA`, UI shows Amber coverage warning |
| 3 | Query analytics for mature cohort (≥ 80% coverage) | Status `HIGH_COVERAGE`, UI shows Emerald high confidence indicator |
| 4 | View Longitudinal Cohort Progression with < 2 periods | Empty progression array, status `INSUFFICIENT_DATA` (no single-point line) |
| 5 | View Longitudinal Cohort Progression with ≥ 2 months | Multi-period progression table with score change & active student counts |
| 6 | View Teacher Outcomes for student with pre/post evals | Baseline & follow-up attempt counts, elapsed days, percentage-point delta, and non-target comparative delta |
| 7 | Check non-causal disclaimer on all intervention UI views | Observational disclaimer clearly displayed across Admin and Teacher tabs |

