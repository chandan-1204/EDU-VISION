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

### Frontend Build Verification
- TypeScript compilation (via Vite build)
- Import resolution
- Production bundle generation

## Running Tests

### Full Backend Suite
```bash
cd backend
python -m pytest tests/ -q
```

### Specific Phase
```bash
python -m pytest tests/test_phase44_security_hardening.py -v
```

### Security Tests Only
```bash
python -m pytest tests/test_phase44_security_hardening.py tests/test_institution_isolation.py -v
```

### Frontend Build
```bash
cd frontend
npm run build
```

## Final Test Results

> Results from Phase 45 final regression run.

*(Updated after test execution — see walkthrough for final counts)*

### Backend
- **Total test files**: 36
- **Framework**: pytest
- **Expected**: Zero failures, zero unexpected regressions

### Frontend
- **Build tool**: Vite
- **TypeScript**: Strict mode via tsconfig
- **Expected**: Zero build errors

### Database
- **Migration tool**: Alembic
- **Head**: `cd34ef56ab78` (single head)
- **Status**: Consistent, no pending migrations
