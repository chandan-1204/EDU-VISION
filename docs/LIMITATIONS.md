# EDU-VISION — Known Limitations

> Genuine limitations discovered during the Phase 45 final audit.
> These are intentional non-features or architectural constraints, not bugs.

---

## 1. Rate Limiting [RESOLVED — Phase 46]

Distributed sliding-window rate limiting is implemented with **Redis-backed sorted sets (ZSET)**, providing consistent rate enforcement across multiple backend instances with automatic TTL key expiry. A thread-safe in-memory sliding-window limiter remains active as an automatic graceful fallback when Redis is unconfigured or unreachable.

## 2. Real-Time Notifications [RESOLVED — Phase 47]

Real-time notification delivery is implemented via an **authenticated WebSocket endpoint** (`/api/v1/notifications/ws`). **PostgreSQL remains the persistent source of truth** for all notifications. Real-time events, unread count synchronization, automatic exponential-backoff reconnection, and offline notification catch-up are fully supported with strict user and institution isolation. The REST API polling mechanism remains intact as a reliable fallback.

## 3. Analytics Data Dependency [RESOLVED — Phase 48]

A deterministic **Analytics Data Coverage & Evidence Quality Layer** explicitly exposes data completeness and statistical confidence rather than masking sparse or missing data. Analytics endpoints expose `total_students`, `students_with_evaluations`, `students_without_evaluations`, `evaluation_count`, `evaluation_coverage_percentage`, `time_span_days`, and minimum sample thresholds. Completeness tiers (`NO_DATA`, `INSUFFICIENT_DATA`, `LIMITED_DATA`, `SUFFICIENT_DATA`, `HIGH_COVERAGE`) and confidence ratings (`NONE`, `INSUFFICIENT`, `LOW`, `MEDIUM`, `HIGH`) are derived using transparent, deterministic rules without LLMs. Zero-evaluation cohorts safely return valid responses with explicit null/empty metrics and zero-division protection. Longitudinal trends are only produced when $\ge 2$ distinct observation periods exist, avoiding misleading single-point lines.

## 4. Intervention Outcomes — Non-Causal [RESOLVED & FORMALIZED — Phase 48]

Intervention progress tracking is formalized as an **evidence-aware observational evaluation** rather than a causal claim. The system explicitly separates **Baseline** (pre-intervention observations, baseline average), **Intervention** (lifecycle dates, duration, target topic/gap), and **Follow-up** (post-intervention evaluations, observed percentage-point delta, elapsed days, and reference non-target topic comparisons). The API schemas and dashboards strictly mandate non-causal language (`"Observed change following intervention — observational; does not establish causation"`) and provide clear evidence quality ratings (`HIGH`, `MODERATE`, `LIMITED`, `INSUFFICIENT`). Unless a formal randomized controlled study design is introduced in the future, intervention metrics remain strictly observational and non-causal.

## 5. PDF Report Generation [RESOLVED — Phase 49]

Native, styled, professional academic PDF reporting is implemented via **ReportLab in-memory document generation** (`io.BytesIO`). Both **Individual Student 360° Academic Intelligence Reports** and **Institution-Scoped Cohort Intelligence Reports** are downloadable as formatted PDF documents (`GET /api/v1/teacher/students/{student_id}/academic-report/pdf` and `GET /api/v1/teacher/reports/cohort/pdf`). The generator directly consumes verified Phase 40 and Phase 48 structured models without recalculating metrics or triggering redundant database queries. Documents feature deterministic two-pass page numbering (`NumberedCanvas`), branded typography, KPI metric cards, topic mastery tables, learning gap diagnoses, personalized directives, historical faculty interventions, Phase 48 evidence quality indicators, and mandatory observational non-causal safeguards. Zero temporary files are written to disk. Existing structured JSON reporting and export endpoints remain completely preserved.


## 6. Teacher-Class Assignment [RESOLVED — Phase 50]

Normalized academic hierarchy and granular teacher-class-subject assignment scoping are fully implemented. The normalized domain model (`Department`, `AcademicYear`, `AcademicSemester`, `AcademicSection`, `Subject`, `ClassOffering`, `StudentEnrollment`, `TeacherAssignment`) replaces institution-wide teacher visibility with strict class-offering scoping. A teacher can only access, assess, track interventions for, and generate reports on students who are actively enrolled in at least one class offering assigned to that teacher. Unassigned teachers or teachers attempting to access students from other sections/subjects/colleges are rejected with `403 Forbidden`. The Admin Academic Management API and frontend dashboards provide intuitive controls to configure departments, subjects, sections, offerings, enrollments, and teacher assignments. Super Admin retains global visibility; College Admin retains institution-wide visibility; Students retain self-only access.

## 7. Single-Sign-On (SSO)

Authentication is via **email/password with OTP verification**. Integration with enterprise SSO providers (SAML, OAuth2/OIDC, LDAP) is not implemented. Organizations requiring SSO would need to extend the authentication module.

## 8. File Storage

Uploaded documents are stored on the **local filesystem** (`uploads/` directory). For production deployment, a cloud object storage service (e.g., AWS S3, Google Cloud Storage) would be recommended for durability, scalability, and CDN integration.

## 9. Vector Store Scalability

Document embeddings are stored in **ChromaDB** (local file-based vector database). For large-scale deployments with millions of document chunks, a managed vector database service (e.g., Pinecone, Weaviate, Qdrant) may provide better performance and scalability.

## 10. Frontend Routing

The frontend uses a **state-machine-based client-side router** rather than a dedicated routing library (e.g., React Router). This means browser URL history and deep-linking are limited. Users cannot bookmark specific pages (except `/admin` and `/notifications` which have URL-based detection).

## 11. Concurrent Rate Limiter Memory [RESOLVED — Phase 46]

Rate limiter state is offloaded to **Redis sorted sets with automatic key TTL expiry (`EXPIRE`)**, ensuring stale entries do not accumulate in Python process memory. The in-memory fallback retains bounded LRU pruning for single-instance scenarios.

## 12. Internationalization (i18n)

The platform UI and API responses are **English-only**. Multi-language support is not implemented. Adding i18n would require translating UI strings, API error messages, and academic terminology.
