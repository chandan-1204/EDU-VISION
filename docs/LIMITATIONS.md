# EDU-VISION — Known Limitations

> Genuine limitations discovered during the Phase 45 final audit.
> These are intentional non-features or architectural constraints, not bugs.

---

## 1. Rate Limiting

**In-memory sliding window rate limiter** is suitable for single-instance deployment. For multi-instance production behind a load balancer, the limiter should be replaced with a shared store (e.g., Redis) to ensure consistent rate enforcement across instances.

## 2. Real-Time Notifications

Current notifications are **application-level alerts stored in PostgreSQL** and retrieved via polling (`GET /notifications`). They are not real-time push notifications. For real-time delivery, WebSocket or Server-Sent Events (SSE) integration would be required.

## 3. Analytics Data Dependency

Institution analytics depend on **available evaluation data**. Newly created institutions with no student evaluations will show empty analytics. Analytics accuracy improves as students complete more evaluations over time.

## 4. Intervention Outcomes — Non-Causal

Intervention outcome metrics (before/after score comparison) are **observational and non-causal**. A positive score delta following an intervention does not prove causation. The system uses language like "observed following" rather than "caused by."

## 5. PDF Report Generation

Academic reports are generated as **structured JSON** and can be exported as downloadable JSON files. Native **PDF report generation** (styled/formatted PDF export) is not included. External tools or libraries would be needed to convert JSON reports to formatted PDF documents.

## 6. Teacher-Class Assignment

The platform does not implement **explicit teacher-to-class assignment** (e.g., "Teacher X teaches Section A of Subject Y"). Instead, teachers have institution-scoped access to all students within their college. A formal class assignment system would enable more granular teacher-student access control.

## 7. Single-Sign-On (SSO)

Authentication is via **email/password with OTP verification**. Integration with enterprise SSO providers (SAML, OAuth2/OIDC, LDAP) is not implemented. Organizations requiring SSO would need to extend the authentication module.

## 8. File Storage

Uploaded documents are stored on the **local filesystem** (`uploads/` directory). For production deployment, a cloud object storage service (e.g., AWS S3, Google Cloud Storage) would be recommended for durability, scalability, and CDN integration.

## 9. Vector Store Scalability

Document embeddings are stored in **ChromaDB** (local file-based vector database). For large-scale deployments with millions of document chunks, a managed vector database service (e.g., Pinecone, Weaviate, Qdrant) may provide better performance and scalability.

## 10. Frontend Routing

The frontend uses a **state-machine-based client-side router** rather than a dedicated routing library (e.g., React Router). This means browser URL history and deep-linking are limited. Users cannot bookmark specific pages (except `/admin` and `/notifications` which have URL-based detection).

## 11. Concurrent Rate Limiter Memory

The in-memory rate limiter stores request timestamps in Python dictionaries. Under extremely high concurrent traffic, memory usage grows proportionally. The automatic purge mechanism limits this, but dedicated rate limiting infrastructure is recommended for high-traffic production deployments.

## 12. Internationalization (i18n)

The platform UI and API responses are **English-only**. Multi-language support is not implemented. Adding i18n would require translating UI strings, API error messages, and academic terminology.
