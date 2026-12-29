# RADA Coffee V3 — Canonical Agent Instructions

This is the canonical project instruction source for Codex, Claude Code, Gemini CLI, DeepSeek, and other AI coding agents. Tool-specific entry points may add invocation mechanics but must not duplicate or contradict project policy here.

## 1. Project identity and mission

RADA Coffee V3 is a multi-tenant software product for cafés and restaurants. It compares camera-derived observations of physical product handovers with point-of-sale (POS) records, classifies eligible discrepancies, estimates commercial impact, and provides operational/business reporting.

An anomaly is a commercial discrepancy, not proof of employee misconduct, theft, fraud, or intent. POS is the financial source of truth; computer vision (CV) supplies observations and does not replace sales records.

Repository layout: apps/web (frontend), services/cloud-api (Cloud), services/edge-runtime (Edge), packages/contracts (shared contracts), infrastructure (Docker Compose and supporting files), docs (architecture/development/operations/decisions), references (controlled specifications and source material), tests (automated suites).

## 2. Mandatory inspection before every task

Before changing files or recommending implementation:

1. Read this file and the root README.
2. Inspect repository structure relevant to the task; read relevant service/package documentation and code.
3. Read applicable architecture documentation, ADRs, UML, API/contracts, and governing business specification. Do not infer rules from code or older documents when a current controlled source exists.
4. Inspect Git status and existing diffs before editing. Treat pre-existing modifications and untracked files as user-owned. Never overwrite, discard, reformat, or absorb unrelated changes.
5. Identify applicable requirement/decision IDs and statuses. Record material assumptions and conflicts.
6. If a source is missing or contradictory, continue independent work where safe and report the exact unresolved point. Do not invent the missing decision.

The governing controlled specification is `references/RADA_COFFEE_FINAL_BUSINESS_RULES_V3.7.md` (document baseline V3.6-R1). Original source is preserved under `references/archive/`. The interface expansion is `docs/architecture/interface-contracts.md`; it is PROPOSED and does not amend the governing specification. The architecture addendum is `docs/architecture/RADA_COFFEE_V3_TECHNICAL_DESIGN_SPECIFICATION.md`.

## 3. Technology stack and responsibilities

| Area | Stack | Responsibility |
|---|---|---|
| Frontend | Next.js, TypeScript | Business/SuperAdmin dashboards, configuration, device/model management, analytics and typed API use. |
| Cloud | Python, FastAPI, PostgreSQL; SQLAlchemy and Pydantic specified. Docker Compose supports local development. | Authentication/authorization, tenant/site management, POS integrations, central configuration, business rules, category mapping, reconciliation, audit, notifications, analytics/reporting, device management and model registry. |
| Edge | Rust, Tokio, GStreamer, ONNX Runtime, SQLite; SQLx, Serde, Reqwest specified. | Local camera/video processing, inference, independent per-camera tracking, camera-derived event generation, durable local persistence, offline queue/sync, model/runtime lifecycle and device health. |
| Shared contracts | Shared contract package and versioned wire schemas | Explicit Cloud/Edge and frontend/backend DTOs, compatibility and validation. |

Initial Cloud realization is a modular monolith with a background worker. Keep modules in-process unless measured operational, scaling, or security needs justify separate deployment. Do not create unnecessary microservices.

## 4. Architectural boundaries

- Cloud owns authentication/authorization, POS connectivity, canonical tenant/device configuration, category-to-commercial mapping, all commercial business rules, reconciliation, anomaly classification, financial estimates and reporting.
- Edge owns camera processing, inference, tracking, camera-derived observations, local durable storage, offline operation and synchronization.
- Never add a duplicate Business Rules Engine, POS matching, commercial category mapping, anomaly classification, or financial calculation to Edge.
- Frontend owns presentation and interaction state, not authorization truth, financial calculations, reconciliation, or authoritative business validation.
- POS is the financial source of truth. CV evidence may support discrepancy detection but is not a financial sale record or accusation.
- Edge continues locally during Internet interruption, durably queues observations, and synchronizes idempotently after reconnection.
- MVP target: one shared ONNX Runtime inference engine and one loaded model session per Edge Box. Camera acquisition/video pipelines and tracking state remain independent per camera. Initial bounded concurrency is one in-flight request. Added concurrency requires reproducible benchmarks. Round-robin is proposed, not approved.
- Do not assume performance targets are achieved until benchmarked on representative hardware.
- No direct Edge-to-POS or Edge-to-Cloud-database connection. Edge communicates with Cloud through authenticated, versioned contracts. RTSP acquisition stays local to Edge.

## 5. Approved decisions and constraints

- Hybrid Python Cloud and Rust Edge architecture is approved.
- Next.js + TypeScript frontend, Python + FastAPI + PostgreSQL Cloud and Rust + Tokio + GStreamer + ONNX Runtime + SQLite Edge are established.
- Cloud performs commercial reconciliation; Edge performs camera/CV operations.
- Initial Cloud–Edge communication is REST over HTTPS/TLS with JSON, unique event IDs, versioned contracts, authenticated device communication and idempotent synchronization.
- Edge offline persistence/synchronization is required.
- ADR-EDGE-002 approves architectural direction: independent camera pipelines/tracking with shared ONNX model session and centralized inference scheduling. Numeric capacity is not a production claim; benchmark requirements remain.
- Docker Compose is used for local development and part of the documented deployment direction.
- Tenant isolation is enforced server-side across API, persistence and storage. Never trust tenant/site scope supplied only in a request body.
- Secrets must be scoped, protected, revocable, masked and excluded from logs/API responses.
- Preserve auditability, source/event time and receipt time, idempotency and historical integrity.

Approval of a direction does not approve every implementation detail, threshold, API path, numerical value or adjacent proposal.

## 6. Business requirements and decision-status governance

Preserve the controlled inventory exactly: R1–R39, TD1–TD32, P1–P27 and ADR-EDGE-002. Do not renumber, reuse, silently remove, or redefine them. The architecture addendum at `docs/architecture/RADA_COFFEE_V3_TECHNICAL_DESIGN_SPECIFICATION.md` additionally records P28 as PROPOSED and U19–U25 as UNRESOLVED; those addendum identifiers do not extend or alter the controlled inventory or change any approval status or rule.

Status meanings:

- APPROVED: expressly adopted requirement/decision, within its stated scope.
- PROPOSED: suggested behavior or implementation awaiting explicit approval; never binding merely because it is documented or adjacent to an approved item.
- UNRESOLVED: behavior is missing, ambiguous, or conflicting; do not choose a business outcome silently.
- DEFERRED: explicitly postponed; do not implement unless scope is reopened.
- SUPERSEDED: retained for history and replaced by a later approved decision; follow the replacement and preserve traceability.

Current status guidance:

- R1–R39 are the approved business-rule baseline, subject to explicitly stated unresolved sub-decisions and proposal dependencies.
- TD1–TD7, TD9–TD11 are approved technical baseline; numeric capacity remains target-only.
- TD8 monitoring direction is approved; thresholds unresolved.
- TD12–TD18 establish approved interface/responsibility direction; details tied to P14–P19 remain proposed.
- TD19–TD30 remain proposed where dependent on P20–P27.
- TD31–TD32 establish approved deployment direction subject to site feasibility.
- ADR-EDGE-002 approves architecture direction; scheduler policy, numeric capacity and production performance remain proposed or unvalidated.
- P14–P27 remain PROPOSED. No document or implementation promotes them.
- The controlled specification records unresolved matching, replay/correction, refund, tolerance, source coverage, privacy/retention and other decisions. Consult its registers before changing related behavior.

Do not invent, infer, or “complete” business rules. A safe technical default must be labeled PROPOSED and isolated where approval is pending.

## 7. Engineering standards

### Python
Use annotations on public functions and domain boundaries; use Pydantic for validated transport DTOs and explicit domain types. Keep FastAPI, SQLAlchemy, provider SDKs and infrastructure in adapters. Keep business rules testable without web/database frameworks. Do not block the event loop. Use Decimal for financial arithmetic. Make transactions, tenant scoping, idempotency and audit explicit. Map typed errors safely; do not leak stack traces, SQL details, credentials or provider payloads.

### Rust
Use explicit ownership; avoid unjustified shared mutable state. Bound channels and queues. Do not block Tokio executor threads with GStreamer/ONNX; isolate blocking work. Keep source/tracker state per camera. Share ONNX session only under documented thread-safety/concurrency constraints. Propagate typed errors with component/retryability context. Treat cancellation/shutdown as lifecycle behavior. Commit events locally before treating them durable; never silently drop unacknowledged events. Release resources in controlled shutdown.

### TypeScript
Use strict typing and centralized typed API client for auth attachment, transport, request IDs, decoding, timeout and common errors. Use explicit DTOs derived from backend contracts. Do not duplicate backend business logic or treat client validation as authoritative. Keep device secrets out of browser state and logs.

Across languages, prefer minimal changes and repository patterns. Avoid speculative abstractions, unnecessary dependencies, broad refactors and hidden fallbacks.

## 8. Interface and API contract requirements

For significant interfaces, define owner, responsibility, operations/signatures, request/response DTOs, stable errors, pre/postconditions, idempotency, dependencies, adapters and test boundaries. Keep domain interfaces framework/vendor independent. Use Python Protocol or Rust traits at meaningful substitution/lifecycle/async seams; do not turn every class/value into an interface.

Separate Business, Control/SuperAdmin and machine Device API audiences and scopes. Enforce authorization server-side on every operation. Version public/wire contracts and define compatibility, validation, timestamps, identity fields, retries and duplicate behavior. Keep event time separate from receipt time. Validate at trust boundaries. Use safe errors with stable codes and correlation IDs. Keep POS provider formats behind Cloud connector adapters. Treat detailed routes, DTOs, limits, credentials, retries and other choices in docs/architecture/interface-contracts.md as PROPOSED unless the controlled specification explicitly marks them APPROVED.

## 9. UML and architecture documentation

Store PlantUML under docs/architecture/uml/ and keep diagrams aligned with code and specification. Document relevant system context, component, deployment, sequence, package, class/interface and lifecycle views for architecture changes. Label proposed/unresolved behavior and do not present targets as deployed facts.

Validate PlantUML syntax with available tools; if unavailable, say syntax rendering was not performed and describe structural checks. Update architecture indexes and relevant decision/contract documents. Preserve prior decision traceability. Do not casually edit controlled business requirements.

## 10. Database, security and tenant isolation

PostgreSQL is the Cloud relational system of record; SQLite is Edge local durable store/queue. Redis is transient coordination/cache, never the sole store for critical events or financial records. Use migrations for schema changes; preserve history and external IDs. Use transactions for coupled business/audit writes and outbox signaling where appropriate.

Scope every data access by authorized tenant and establishment. Enforce isolation in queries and suitable database constraints/policies; test cross-tenant reads/writes. Never expose PostgreSQL/Redis publicly. Use TLS for public and Edge communication. Never commit secrets or print them in logs. Validate external input and follow approved retention/deletion policy; do not invent policy when unresolved.

## 11. Testing and validation standards

Inspect test conventions and run the smallest relevant suite for changed behavior; expand checks for shared boundaries/contracts. Add or modify tests for behavior changes unless task scope explicitly prohibits. Cover negative authorization/tenant cases, duplicate/retry behavior and failures where relevant. Use unit tests for domain logic, adapter contract tests, integration tests for DB/transactions, and provider/hardware tests only when required. For Edge, cover offline durability, duplicate acknowledgements, bounded queues, per-camera failure isolation and shutdown where relevant. Validate API schemas and migration tenant scoping. Run repository-defined formatting, lint, type and test commands as relevant. Report exact commands and actual outcomes; never claim an unrun or failed check passed.

## 12. Git and change management

Check Git status before and after. Pre-existing untracked/modified files are user-owned. Do not overwrite unrelated work, commit, push, force-push, reset, delete branches or discard work unless explicitly requested. Keep changes scoped; review complete diff including untracked files. Do not modify application code for documentation-only tasks. Request required authorization for actions outside the workspace or destructive actions.

## 13. Implementation workflow

1. Inspect instructions, repo state, relevant sources/specs and tests.
2. Identify affected components, boundaries, requirement IDs and statuses.
3. State material assumptions; resolve routine choices without unnecessary interruption.
4. Make the smallest maintainable authorized change. Do not start migrations or broad rewrites from a proposal alone.
5. Update required tests and documentation.
6. Run relevant validation, inspect output, review diff and Git status.
7. Handoff changed files/behavior, rationale, validation commands/results, unresolved risks/decisions and status.

If blocked by approval or missing business decision, complete independent authorized work and report the exact blocker.

## 14. Documentation maintenance

Keep root and package READMEs accurate. Keep business truth in the controlled specification, approved architecture decisions in decision records, interface detail in contract docs, implementation behavior in code/tests. Mark proposals clearly. Record approval source/date before changing status. Preserve superseded history. When docs conflict, prefer current controlled specification and report conflict. Tool-specific files are entry points, not alternate policy sources.

## 15. Agent handoff and reporting

At completion report:

- CHANGED: files and substantive changes.
- VERIFIED: commands/checks and actual results.
- ISSUES: unresolved decisions, failed/unavailable checks or assumptions, or None.
- GIT STATUS: relevant post-change state; explicitly say if uncommitted.

For resumed/delegated work hand off objective, inspected sources, requirement/decision IDs, edits, exact validation, remaining work and ownership/conflicts. Never claim completion while work or validation remains.
