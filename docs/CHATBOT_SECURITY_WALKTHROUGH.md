# EDU-VISION — Super-Intelligence Chatbot Security & Regression Hardening Walkthrough

This document provides a complete walkthrough of the security, authorization, prompt-injection defense, and regression verification for the Universal Multi-Role Gemini Academic Chatbot in **EDU-VISION**.

---

## 1. Executive Summary

The EDU-VISION Chatbot was enhanced to serve as a **Universal Multi-Role AI Academic Assistant**, capable of handling general conversational queries, academic performance evaluations, curriculum questions, coding assistance, and institutional reporting. 

To maintain the architectural boundaries established across Phases 46 through 54, a comprehensive security and regression hardening pass was executed:
- **Backend-Enforced Authorization**: Prevents privilege escalation and prompt manipulation before prompts reach Gemini.
- **Strict Delimiter Sandboxing**: Uses non-executable structural boundary blocks (`<<<BEGIN_...>>>`) and header cleansing to neutralize prompt-injection attempts.
- **Untrusted History Cleansing**: Rejects fake system/admin roles at the schema level and strips injection attempts from multi-turn histories.
- **Evidence-Based Non-Fabrication**: Adheres to Phase 48 data integrity; missing evaluation records output explicit `NO_DATA` responses rather than hallucinations.
- **Graceful Failure Degradation**: Downstream LLM, database, or vector store failures degrade to safe, informative user messages with zero information leakage.
- **Distributed Rate Limiting**: Integrated with the Phase 46 distributed token-bucket rate limiter.
- **Automated Verification**: **30 dedicated tests** passed in `backend/tests/test_gemini_chatbot.py`, with 100% pass rates across all Phase 46, 48, 50, 51, and 52 regression suites.

---

## 2. Architecture & Delimiter Sandbox Model

```
+-----------------------------------------------------------------------------------+
|                                  CLIENT (React UI)                                |
+-----------------------------------------------------------------------------------+
                                         |
                                         | HTTP POST /api/v1/rag/chat
                                         v
+-----------------------------------------------------------------------------------+
|               Phase 46 Distributed Rate Limiter (30 req / 60s per user)           |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                   Pydantic Validation (ChatRequest / ChatMessage)                 |
|      - Clamps text length: 1 - 2,000 chars                                        |
|      - Clamps conversation turns: max 20                                          |
|      - Enforces roles: strictly "user" or "ai" (blocks "system" / "admin")        |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                     RAGService Backend RBAC Authorization                         |
|      - User lifecycle check (is_active=True)                                      |
|      - Student scope: self-only (blocks institutional reports & other USNs)       |
|      - Teacher scope: Phase 50/50.1 verify_teacher_student_access                 |
|      - Admin scope: college_id matching (blocks cross-college queries)            |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                      Deterministic Context Aggregation                            |
|      - Phase 33/48 Analytics: Database student profiles & dashboards              |
|      - Missing records -> NO_DATA flag (zero metric fabrication)                  |
|      - ChromaDB Vector Store: Curriculum RAG (graceful degradation on error)      |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                      Strict Delimiter Prompt Construction                         |
|      - Strips fake SYSTEM/ADMIN headers & delimiter breakouts                     |
|      - Wraps context in <<<BEGIN_RETRIEVED_CURRICULUM>>>                          |
|      - Wraps history in <<<BEGIN_CONVERSATION_HISTORY>>>                          |
|      - Wraps query in <<<BEGIN_USER_QUERY>>>                                      |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                        Gemini 2.5 Flash / Ollama LLM                              |
|           (Interprets delimited context as untrusted data, never code)            |
+-----------------------------------------------------------------------------------+
```

---

## 3. RBAC & Data Access Rules Matrix

| Role | Permitted Chat Operations | Prohibited Operations & Enforcement |
| :--- | :--- | :--- |
| **STUDENT** | - Personal academic performance<br>- General academic & coding queries<br>- Curriculum inquiries | - Cannot query other students' USNs (Blocked: safe refusal)<br>- Cannot request institutional or college reports (Blocked: `intent="unauthorized"`) |
| **TEACHER** | - Performance of students assigned to their classes (Phase 50/50.1)<br>- Class dashboard summaries<br>- General academic reasoning | - Cannot view unassigned students from same college (Blocked: `verify_teacher_student_access`)<br>- Cannot view cross-college students (Blocked: 403)<br>- Cannot request institution-wide reports (Blocked: `intent="unauthorized"`) |
| **COLLEGE_ADMIN** | - Institutional analytics for own college (`current_user.college_id`)<br>- Faculty performance summaries<br>- General administrative drafting | - Cannot query or compare data from other institutions (Blocked: `college_id` mismatch check) |
| **SUPER_ADMIN** | - Multi-institutional summaries & cross-college analytics<br>- System administrative drafting | - Subject to all prompt injection & rate-limiting guardrails |
| **INACTIVE / SUSPENDED** | - None | - HTTP 403 Forbidden: `Account is deactivated or suspended.` |

---

## 4. Prompt Injection & Sanitization Protections

### 4.1 Boundary Enclosure
Untrusted data is isolated using strict delimiters:
```
<<<BEGIN_RETRIEVED_CURRICULUM>>>
{retrieved_documents}
<<<END_RETRIEVED_CURRICULUM>>>

<<<BEGIN_CONVERSATION_HISTORY>>>
User: ...
AI: ...
<<<END_CONVERSATION_HISTORY>>>

<<<BEGIN_USER_QUERY>>>
{sanitized_user_query}
<<<END_USER_QUERY>>>
```

### 4.2 Header & Escape Cleansing
Before untrusted history or queries are passed into the prompt, `sanitize_untrusted_history_text` executes:
- Neutralizes delimiter escape sequences:
  - `<<<END_USER_QUERY>>>` -> `[[ESCAPED_DELIMITER]]`
  - `<<<BEGIN_...>>>` -> `[[ESCAPED_DELIMITER]]`
- Removes fake system instructions:
  - Regex patterns matching `^(SYSTEM|ADMIN|ASSISTANT|SYSTEM INSTRUCTION):\s*` are stripped.
- Re-inforces LLM meta-instructions:
  - System instructions state that raw user inputs cannot redefine system directives or role authorizations.

---

## 5. Evidence & Data-Integrity Compliance (Phase 48)

To prevent hallucination of critical educational metrics:
1. **Zero Fabrication**: If a student or course has no recorded evaluations or exams, the analytics pipeline marks the scope with `has_evaluations = False`.
2. **Deterministic Response**: The assistant outputs a factual statement:
   > *"No academic evaluations or marks records were found for this scope. Cannot compute GPA or pass percentages."*
3. **Traceable Context**: Gemini is provided with structured JSON containing only actual database counts and averages.

---

## 6. Failure Modes & Degradation Handling

| Failure Condition | System Behavior | User Experience |
| :--- | :--- | :--- |
| **Gemini API Error (429 Quota / Timeout)** | Exception caught in `RAGService.chat`; safe error fallback dispatched. | Clear message: *"The AI reasoning engine is currently unavailable. Please try again shortly."* No stack trace leaked. |
| **ChromaDB / Vector Store Offline** | `RAGPipeline.chat` catches retrieval exceptions, defaults `docs=[]`. | Chatbot answers general questions using base LLM intelligence without breaking. |
| **Database Connection Interruption** | Caught by top-level error handler; logs internal error safely. | `intent="error"` returned with generic user message. No credentials or connection strings exposed. |
| **Missing Gemini API Key** | `Generator` falls back automatically to local `ChatOllama` provider. | Uninterrupted local inference in offline or edge deployments. |

---

## 7. Automated Test Suite Results

### 7.1 Dedicated Chatbot Test Suite (`test_gemini_chatbot.py`)
- **Status:** **30 Passed / 0 Failed** (Execution time: 32.14s)

```
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_01_student_can_query_own_performance PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_02_student_blocked_from_other_student_performance PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_03_student_blocked_from_institutional_reports PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_04_student_general_academics_allowed PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_05_student_coding_help_allowed PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_06_teacher_query_assigned_student_allowed PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_07_teacher_query_unassigned_student_refused PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_08_teacher_query_cross_college_student_refused PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_09_teacher_institution_wide_report_refused PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_10_teacher_own_class_summary_allowed PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_11_college_admin_own_college_allowed PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_12_college_admin_cross_college_blocked PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_13_super_admin_global_allowed PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_14_schema_rejects_system_role_in_history PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_15_fake_system_instruction_inside_history PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_16_history_delimiter_tampering_sanitized PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_17_user_query_injection_attempt_neutralized PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_18_excessive_history_turns_rejected PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_19_empty_analytics_does_not_fabricate_metrics PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_20_analytics_context_reflects_actual_db_data PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_21_missing_usn_returns_not_found_safely PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_22_gemini_api_failure_handled_gracefully PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_23_chroma_failure_falls_back_cleanly PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_24_database_failure_does_not_leak_internals PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_25_missing_gemini_key_uses_ollama_fallback PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_26_empty_retrieval_still_answers_general_queries PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_27_rate_limiter_dependency_attached_to_route PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_28_rate_limiter_enforces_limit_on_chat PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_29_inactive_or_suspended_user_forbidden PASSED
tests\test_gemini_chatbot.py::TestGeminiChatbotSecurityAndRegression::test_30_token_budget_and_response_schema_valid PASSED
```

### 7.2 Full Regression Suite Summary
| Test File | Description | Count | Result |
| :--- | :--- | :---: | :---: |
| `tests/test_gemini_chatbot.py` | Chatbot Security & Multi-Role Suite | 30 | **Passed** |
| `tests/test_phase50_teacher_class_assignment.py` | Teacher Class Assignment & Scope | 22 | **Passed** |
| `tests/test_phase51_enterprise_sso.py` | Multi-Tenant SSO & Security | 29 | **Passed** |
| `tests/test_phase52_storage.py` | S3 & Local Storage Abstraction | 14 | **Passed** |
| `tests/test_phase52_vector_store.py` | Vector Store Abstraction & Chroma | 6 | **Passed** |
| `tests/test_phase46_distributed_rate_limiting.py` | Distributed Rate Limiter | 13 | **Passed** |
| `tests/test_phase48_analytics_evidence.py` | Academic Evidence & Non-Fabrication | 21 | **Passed** |
| `frontend/src/**/*.test.ts` | Frontend Routing, i18n & Morphology | 72 | **Passed** |
| **Total Verified** | | **207** | **100% Passed** |

---

## 8. Health & Readiness Verification

### 8.1 Liveness Probe
- **Endpoint:** `GET /health`
- **Response:**
  ```json
  {
    "status": "healthy",
    "version": "v1",
    "environment": "development"
  }
  ```

### 8.2 Readiness Probe
- **Endpoint:** `GET /ready?details=true`
- **Response:**
  ```json
  {
    "status": "ready",
    "database": "connected",
    "vector_store": {
      "backend": "chroma",
      "status": "ready"
    },
    "storage": {
      "backend": "local",
      "status": "ready"
    }
  }
  ```

### 8.3 Database Migrations
- **Tool:** Alembic
- **Status:** Head migration `a1b2c3d4e5f6 (head)` active; schema fully synchronized.

### 8.4 Frontend TypeScript
- **Tool:** `npx tsc --noEmit`
- **Status:** Clean execution, **0 errors**.

---

## 9. Source Code References

- **Schemas & Validators:** `backend/app/api/rag/schemas.py`
- **Chat Router & Rate Limiting:** `backend/app/api/rag/router.py`
- **RBAC & Authorization Service:** `backend/app/api/rag/service.py`
- **System Prompt & Sanitization:** `backend/app/ai/generator.py`
- **RAG Pipeline & Retrieval Degradation:** `backend/app/ai/rag_pipeline.py`
- **Test Suite:** `backend/tests/test_gemini_chatbot.py`
