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

## 7. Single-Sign-On (SSO) [RESOLVED — Phase 51]

Enterprise OpenID Connect (OIDC) Authorization Code Flow authentication is fully implemented with a vendor-neutral provider abstraction supporting Google Workspace, Microsoft Entra ID / Azure AD, and generic OIDC providers. Local email/password + OTP authentication remains completely preserved.

### Key Architectural Safeguards:
- **Authentication vs. Authorization Separation**: The external IdP authenticates identity only. EDU-VISION's local identity and RBAC layer remains strictly authoritative for role assignment, institution affiliation, academic access, and Phase 50 teacher-class-subject scoping. Arbitrary external claims (such as `role='admin'`) are strictly forbidden from escalating privileges.
- **Cryptographic Validation**: Rigorous cryptographic validation of ID tokens (RS256/JWKS signature, issuer, audience, expiration, and anti-replay `nonce`).
- **Anti-CSRF & PKCE**: Cryptographically random state with single-use consumption and PKCE (code verifier/challenge S256).
- **Normalized Mapping**: Stable identity linking via the `external_identities` table on `(issuer, subject)` unique constraint. Zero client secrets or external tokens stored in the database.
- **Safe Browser Redirect**: Browser redirects issue an opaque, single-use, 60-second ticket (`sso_ticket`) that the frontend exchanges backchannel for the session JWT. Zero tokens or secrets ever appear in redirect URLs.
- **Lifecycle & Isolation Enforcement**: Account statuses (`SUSPENDED`, `DEACTIVATED`, `PENDING`) and multi-tenant college boundaries are strictly enforced before EDU-VISION session tokens are issued.

## 8. File Storage [RESOLVED — Phase 52]

File storage has been evolved behind a vendor-neutral **`FileStorage` abstraction**, separating physical binary storage from business logic:
- **Dual Backends**: Supports `LocalFileStorage` (preserved for development, offline deployments, and CI test hermeticity) and `S3FileStorage` (production-ready AWS S3, MinIO, Wasabi, and DigitalOcean Spaces).
- **Multi-Tenant Key Design**: Deterministic, path-traversal-resistant storage keys enforce Phase 30 institution isolation (`institutions/{college_id}/documents/{document_id}/original.pdf`).
- **Data Integrity**: SHA-256 integrity checksums computed on upload, verified on storage write, and preserved in PostgreSQL metadata.
- **Secure Access**: Short-lived HMAC and pre-signed S3 access URLs with strict authorization and stream-based binary download endpoints.
- **Migration Engine**: Idempotent, resumable migration tooling (`FileMigrationService`) to safely transfer existing local documents and extracted figures to object storage with checksum validation.

## 9. Vector Store Scalability [RESOLVED — Phase 52]

Vector storage has been decoupled from local filesystem constraints behind a vendor-neutral **`BaseVectorStore` abstraction**:
- **Dual Backends**: Preserves `ChromaVectorStore` for local development and deterministic test suites while introducing `PGVectorStore` powered by PostgreSQL 16 and the `pgvector` 0.8.0 extension (`Vector(384)`).
- **ACID & Cascade Consistency**: In `PGVectorStore`, text chunks and embeddings live in the relational `document_chunks` table with `ON DELETE CASCADE` foreign keys to `documents`, ensuring vector state cannot drift from document metadata.
- **Deterministic Hashing**: Chunks receive deterministic SHA-256 identifiers based on document ID, source file, page number, and chunk content.
- **Migration & Reindexing**: Bidirectional vector migration service (`VectorMigrationService`) transfers existing Chroma vectors directly into pgvector, complemented by administrative CLI and programmatic reindexing tools (`ReindexService`).

## 10. Frontend Routing [RESOLVED — Phase 53]

Frontend routing has been transitioned to a **declarative, centralized React Router architecture (`react-router-dom` v7)** with full HTML5 browser history and deep-linking support:
- **Canonical Route Hierarchy**: Separate, explicit, first-class routes for public portals (`/`, `/login`, `/register`, `/verify-otp`), student intelligence (`/student/dashboard`, `/student/performance`, `/student/study`, `/student/mock-exam`, `/student/notifications`, `/student/profile`, `/student/settings`), teacher portals (`/teacher/dashboard`, `/teacher/students`, `/teacher/interventions`, `/teacher/reports`), admin governance (`/admin/dashboard`, `/admin/academic`, `/admin/analytics`, `/admin/students`, `/admin/teachers`, `/admin/institution`), and direct resource deep links (`/documents/:documentId`, `/reports/cohort/:offeringId`, `/reports/student/:studentId`).
- **Zero-Flicker Protected Routes**: `ProtectedRoute` and `AuthLoading` integrate cleanly with `AuthContext` session restoration, preventing race conditions or redirect flicker on page reload (F5).
- **Strict Role-Based Guards**: `StudentRoute`, `TeacherRoute`, `AdminRoute`, and `RoleGuard` enforce client-side defense-in-depth boundaries, seamlessly redirecting unauthorized role transitions to `/unauthorized` (403) while the backend API remains authoritative.
- **Safe returnTo Redirects**: Unauthenticated deep-link access safely stores `returnTo` in query parameters with strict protocol-relative and scheme-injection sanitization to prevent Open Redirect vulnerabilities.
- **Enterprise SSO Security**: Preserves single-use opaque `sso_ticket` and OIDC callback exchanges. Tokens are never placed into URLs, and one-time tickets/codes are immediately cleansed from browser history via `replaceState`.
- **404 & 403 Pages**: Branded, role-aware academic fallback pages with safe return navigation and zero confidential leakage.
- **100% Backward Compatibility**: Legacy hash navigation (`#/student/dashboard`) is transparently migrated to standard URLs on mount, and legacy `onNav('...')` callers are routed to canonical paths.

## 11. Concurrent Rate Limiter Memory [RESOLVED — Phase 46]

Rate limiter state is offloaded to **Redis sorted sets with automatic key TTL expiry (`EXPIRE`)**, ensuring stale entries do not accumulate in Python process memory. The in-memory fallback retains bounded LRU pruning for single-instance scenarios.

## 12. Internationalization (i18n) [RESOLVED & MITIGATED FOR UI — Phase 54]

The frontend user interface now features a scalable **Internationalization (i18n) & Localization Architecture** supporting **English (en)** as the canonical fallback and **Kannada (kn)** as a first-class localized language.

### Key Capabilities Introduced in Phase 54:
- **Centralized Localization Engine**: Powered by `i18next` and `react-i18next` with bundled, namespaced catalogs (`common`, `navigation`, `auth`, `student`, `teacher`, `admin`, `notifications`, `errors`).
- **Reactive Language Switching**: In-memory locale switching updates visible UI immediately without requiring full-page reloads.
- **Client Preference Persistence**: User language selection persists in `localStorage` (`edu_vision_language` and `edu_vision_user_settings`) across page refreshes and browser sessions.
- **Accessible Language Selector**: Compact pill selector in topbar header and card selector in Settings with full keyboard accessibility.
- **Route Preservation**: Clean URLs remain unchanged (no `/en/` or `/kn/` prefixes); browser history, deep links, role guards, and SSO callback workflows remain completely preserved.
- **Locale-Aware Formatters**: Native `Intl`-backed formatters for dates, times, numbers, and percentages (preserving mathematical precision).
- **Typography & Font Stack**: Integrated `Noto Sans Kannada`, `Nirmala UI`, and `Tunga` fallbacks to ensure rendering without Unicode artifacts or tofu characters.
- **Safe Document Titles**: Dynamic route-aware document titles translate reactively without leaking PII or secrets.

### Scope Boundaries & Future AI Enhancements:
- **Academic AI / RAG Boundary**: AI-generated responses, RAG document retrieval, vector search, embeddings, exam question generation, and pedagogical reasoning remain in their canonical source language (English) in Phase 54. UI labels surrounding these features are localized; multilingual AI/RAG capabilities are planned for future phases.
- **Backend API Error Codes**: Backend API contracts continue to return structured semantic error codes and canonical English details; localized user-friendly mappings are rendered safely on the frontend.
- **UI Translation Coverage**: All 8 namespaces maintain 100% `en`/`kn` key parity (194/194 keys), though only a subset of views currently invokes `useTranslation()`; expanding coverage to remaining pages is an ongoing enhancement.

## 13. Remaining Environment & Operational Items

- **Git History Secret Rotation**: Previously committed credentials in `backend/.env.example` (Neon PostgreSQL URL and Gmail App Password) have been replaced with placeholders in the working tree, but MUST be rotated externally and purged from Git history via `git filter-repo` before public release.
- **Local Optional Dependencies**: On environments without `reportlab` or `google-genai` installed, install `backend/requirements.txt` and `backend/requirements-ai.txt` to enable native PDF export (`test_phase49_pdf_reporting.py`) and migrate off the legacy `google-generativeai` SDK.
- **Playwright E2E Suite**: Automated headless browser E2E tests are not yet configured in this repository; add Playwright when CI runners have browser dependencies enabled.
- **Historical Alembic Migration**: Migration `92a7f332516b_update_user_roles.py` has a non-reversible enum/data downgrade; all newer migrations (including `b2c3d4e5f6a7_security_hardening_and_onboarding.py`) are reversible.
- **Figma Tooling Lockfile**: `frontend/pnpm-lock.yaml` is retained solely because `frontend/.figma/make/dev.json` references it; `frontend/package-lock.json` is the authoritative lockfile for `npm ci` and CI/CD.

