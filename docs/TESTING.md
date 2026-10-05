# EDU-VISION — Testing Documentation

> Test framework, organization, major test groups, and execution results.

---

## Test Framework

- **Framework**: pytest
- **Language**: Python 3.13
- **Location**: `backend/tests/`
- **Frontend Build**: Vite (includes TypeScript type-checking)

## Test Organization

Tests are organized by phase and feature area. Each major development phase has a dedicated test file.

### Test Files

| File | Phase | Focus Area | Scenarios |
|------|-------|-----------|-----------|
| `test_phase12.py` | 12 | Core RAG pipeline | Document loading, embedding, retrieval |
| `test_phase13.py` | 13 | Enhanced RAG features | Advanced Q&A, context retrieval |
| `test_phase14.py` | 14 | VTU pipeline integration | Scheme alignment, marks-based answers |
| `test_phase15.py` | 15 | Mock exam generation | Exam paper generation, question selection |
| `test_phase15_1.py` | 15.1 | Mock exam edge cases | Additional generation scenarios |
| `test_phase16.py` | 16 | Answer evaluation | Student answer scoring and feedback |
| `test_phase17.py` | 17 | Question analysis | Question type detection, difficulty |
| `test_phase18.py` | 18 | Study intelligence | Study planning, adaptive learning |
| `test_phase19.py` | 19 | Exam readiness | Readiness assessment, predictions |
| `test_phase20.py` | 20 | Performance tracking | Score tracking, trend analysis |
| `test_phase21.py` | 21 | Adaptive learning | Personalized content adaptation |
| `test_phase22.py` | 22 | Advanced RAG features | Enhanced retrieval capabilities |
| `test_phase23.py` | 23 | Diagram processing | Diagram extraction and retrieval |
| `test_phase24.py` | 24 | Full mock exams | Complete exam paper workflow |
| `test_phase25.py` | 25 | Exam intelligence | Prediction and readiness |
| `test_phase26.py` | 26 | Final revision | Revision planning and optimization |
| `test_phase27.py` | 27 | Frontend integration | API integration tests |
| `test_phase31_identity_rbac.py` | 31 | Identity & RBAC | Authentication, roles, permissions |
| `test_phase32_resource_access.py` | 32 | Resource access control | Document access, institution scoping |
| `test_phase33_performance_profile.py` | 33 | Performance profiling | Null-safe metrics, topic breakdowns |
| `test_phase34_classification.py` | 34 | Learner classification | Classification labels, confidence |
| `test_phase35_learning_gaps.py` | 35 | Learning gap detection | Gap types, severity, prioritization |
| `test_phase36_recommendations.py` | 36 | Recommendations | Personalized study plans |
| `test_phase37_teacher_dashboard.py` | 37 | Teacher dashboard | Cohort intelligence, student lists |
| `test_phase38_faculty_interventions.py` | 38 | Faculty interventions | Intervention creation, directives |
| `test_phase39_intervention_tracking.py` | 39 | Intervention tracking | Lifecycle, outcomes, KPIs |
| `test_phase40_academic_reporting.py` | 40 | Academic reporting | Student/cohort reports, export |
| `test_phase41_admin_management.py` | 41 | Admin management | User provisioning, lifecycle |
| `test_phase42_notifications.py` | 42 | Notifications | CRUD, read state, ownership |
| `test_phase43_system_analytics.py` | 43 | System analytics | Institution analytics, filters |
| `test_phase44_security_hardening.py` | 44 | Security hardening | Rate limiting, headers, error masking |
| `test_phase46_distributed_rate_limiting.py` | 46 | Distributed rate limiting | Redis sliding window, fallback, headers, TTL |
| `test_phase47_realtime_notifications.py` | 47 | Real-time notifications | WebSocket connection manager, token auth, real-time dispatch |
| `test_phase48_analytics_evidence.py` | 48 | Advanced analytics & evidence | Data coverage tiers, longitudinal trends, non-causal evidence |
| `test_phase49_pdf_reporting.py` | 49 | Professional PDF reporting | Individual student and cohort PDF generation |
| `test_phase50_teacher_class_assignment.py` | 50 | Teacher-class assignment | Granular class-offering scoping and access control |
| `test_phase51_enterprise_sso.py` | 51 | Enterprise Authentication & SSO | OIDC Authorization Code Flow, IdP abstraction, crypto validation, identity mapping, lifecycle |
| `test_phase52_storage.py` | 52 | Production File Storage | Vendor-neutral FileStorage (local, S3), safe deterministic keys, checksum integrity, file migration |
| `test_phase52_vector_store.py` | 52 | Production Vector Storage | BaseVectorStore abstraction, ChromaDB, PostgreSQL pgvector, vector migration, reindexing |
| `src/router/routing.test.ts` | 53 | Professional Frontend Routing | Declarative routes, protected routes, role guards, returnTo sanitization, SSO callback, deep linking |
| `src/i18n/i18n.test.ts` | 54 | Internationalization & Localization | Catalogs, English fallback, Kannada localization, language switching, persistence, formatters, pluralization, unicode |
| `test_institution_isolation.py` | — | Cross-cutting | Institution boundary enforcement |
| `test_api.py` | — | Core API | Basic API health checks |
| `test_rag_ask.py` | — | RAG | Ask endpoint integration |
| `test_retriever.py` | — | RAG | Retriever component tests |

### Phases Without Dedicated Test Files

The following phases do not have standalone test files. Their functionality is either covered by adjacent phase tests or tested as part of integration scenarios:

- **Phase 28–30**: Covered within Phase 27 and Phase 31 integration tests
- **Phase 15.1**: Has `test_phase15_1.py` as supplementary to Phase 15

## Major Test Groups

### Security Tests (Phase 44)
- Unauthenticated access rejection (401)
- Cross-role access prevention (403)
- Cross-institution access prevention (403)
- IDOR protection (student-to-student)
- Credential leakage prevention
- Input validation (UUID, enum, date, pagination)
- File upload security (extension, path traversal, size)
- Error response sanitization
- CORS configuration safety
- Production security enforcement
- Health/readiness probe verification

### Integration Tests (Phases 31–43)
- Full authentication flow
- RBAC enforcement across all roles
- Institution-scoped data access
- Performance profiling pipeline
- Classification pipeline
- Learning gap detection pipeline
- Recommendation generation pipeline
- Teacher dashboard intelligence
- Faculty intervention lifecycle
- Intervention outcome calculation
- Academic report generation
- Notification lifecycle
- System analytics aggregation

### Distributed Rate Limiting Tests (Phase 46)
- Redis sorted set sliding-window enforcement
- Automatic key expiry & TTL verification
- Graceful in-memory fallback on Redis unavailability
- Rate limit headers (`X-RateLimit-Limit`, `X-RateLimit-Remaining`, `Retry-After`)
- Endpoint limit adherence (`/auth/login`, `/auth/register`, `/rag/mock-exam`, etc.)
- Multi-instance simulation & TESTING mode bypass

### Real-Time Notification Tests (Phase 47)
- Authenticated WebSocket handshake via JWT query token
- Policy violation close code (1008) for invalid/expired tokens
- Multi-connection management per user (multiple devices/tabs)
- Real-time notification dispatch on creation
- Cross-user and cross-institution boundary isolation
- Reconnection and missed notification REST synchronization

### Advanced Analytics & Intervention Evidence Tests (Phase 48)
- Deterministic data coverage calculation (`NO_DATA`, `INSUFFICIENT_DATA`, `LIMITED_DATA`, `SUFFICIENT_DATA`, `HIGH_COVERAGE`)
- Division-by-zero protection across all empty cohort/institution states
- Longitudinal cohort progression requiring ≥ 2 distinct periods
- Evidence-aware intervention tracking (baseline vs. follow-up counts, elapsed days, percentage-point delta)
- Non-causal phrasing safeguards enforced across all response models
- Non-target comparative reference delta verification
- Institution isolation and admin/teacher RBAC enforcement

### Internationalization & Localization Tests (Phase 54)
- Initialization & canonical fallback (English default, fallback on unselected or invalid locales)
- Comprehensive namespace coverage across all 8 catalogs in English and Kannada
- Reactive in-memory language switching without requiring full-page reloads
- Variable interpolation across locales (`{{name}}`, `{{count}}`)
- Natural pluralization rules supported in English and Kannada
- Native `Intl` locale-aware formatters for dates, times, numbers, and percentages (preserving mathematical precision)
- Text direction foundation (`getDirection` -> `ltr`)
- Kannada script Unicode integrity verification (zero `\uFFFD` corruption glyphs)
- Localized dynamic document titles with PII and secret leak protection
- Frontend routing & security preservation (clean canonical URLs, role guards, returnTo sanitization, SSO callback safety)

### Frontend Build Verification
- TypeScript compilation (`npx tsc --noEmit` with zero errors)
- Production bundle generation (`npm run build`)
- React 19 + i18next + react-i18next integration stability

## Running Tests

### Full Backend Suite
```bash
cd backend
python -m pytest tests/ -q
```

### Specific Phase
```bash
cd backend
python -m pytest tests/test_phase51_enterprise_sso.py -v
```

### Frontend Tests (Phase 54 i18n + Phase 53 Routing + Architecture)
```bash
cd frontend
npm test
```

### Frontend Typecheck & Build
```bash
cd frontend
npx tsc --noEmit
npm run build
```

## Final Test Results

> Results from Phase 54 verification run.

### Frontend
- **i18n & Localization Engine**: i18next ^26.4.2 + react-i18next ^17.0.15
- **Routing Engine**: React Router DOM v7.18.4
- **TypeScript**: Strict mode via tsconfig (`npx tsc --noEmit` passing with 0 errors)
- **Unit Tests**: 72 passed, 0 failed across 24 test suites (`npm test`)
  - Phase 54 Internationalization & Localization Suite: 23 passed, 0 failed
  - Phase 53 Routing & Guard Security Suite: 28 passed, 0 failed
  - Morphology Algorithm Suite: 21 passed, 0 failed
- **Build Status**: Clean production bundle built in 681ms via Vite (`npm run build`)

### Backend
- **Total test files**: 41
- **Phase 51 Enterprise SSO tests**: 29 passed, 0 failed (`test_phase51_enterprise_sso.py`)
- **Phase 50 Academic Assignment tests**: 22 passed, 0 failed (`test_phase50_teacher_class_assignment.py`)
- **Phase 47 Real-Time Notification tests**: 14 passed, 0 failed (`test_phase47_realtime_notifications.py`)
- **Phase 46 Distributed Rate Limiting tests**: 13 passed, 0 failed (`test_phase46_distributed_rate_limiting.py`)
- **Phase 44 Security Hardening tests**: 26 passed, 0 failed (`test_phase44_security_hardening.py`)
- **Phase 42 Notifications tests**: 18 passed, 0 failed (`test_phase42_notifications.py`)
- **Phase 32 Resource Access tests**: 18 passed, 0 failed (`test_phase32_resource_access.py`)
- **Phase 31 Identity & RBAC tests**: 22 passed, 0 failed (`test_phase31_identity_rbac.py`)
- **Phase 30 Institution Isolation tests**: 10 passed, 0 failed (`test_institution_isolation.py`)
- **Framework**: pytest
- **Status**: Zero failures, zero regressions across all core suites

### Database
- **Migration tool**: Alembic
- **Head**: `ef56ab78cd90` (single head)
- **Status**: Consistent, applied cleanly (`Phase 51 Enterprise SSO: ExternalIdentity model`)


