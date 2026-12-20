# RADA Coffee V3 — Architecture Interfaces and Contracts

**Status:** PROPOSED implementation specification. This expands, and does not amend, the governing V3.6-R1 specification. No proposal changes R1–R39, TD1–TD32, or P1–P27. Cloud reconciliation remains authoritative; Edge has no business rules or reconciliation engine.

## 1. Conventions

The proposed initial realization is a modular FastAPI backend plus PostgreSQL, Redis for transient coordination and background worker; Rust/Tokio on each Edge Box; Next.js/TypeScript frontend. These are logical modules, not separately deployed microservices. Infrastructure is accessed through adapters. Tenant, establishment and device scope are security context, never trusted only because a caller supplied identifiers.

Signatures and DTOs below are proposed examples. Existing rules take precedence; omitted choices remain unresolved. Timestamps retain source event time separately from receipt time, both UTC. Retryable writes use stable identifiers/idempotency keys. Error codes are proposed stable machine values; no code-to-HTTP-status mapping is approved. Client messages are safe and never disclose secrets or cross-tenant data. Domain code must not depend on framework, ORM or vendor SDK types.

M0.1 error envelope:
```json
{ "error": { "code": "VALIDATION_FAILED", "message": "Request is invalid", "request_id": "uuid", "details": [{"field":"events[0].detected_at","code":"INVALID_TIMESTAMP"}] } }
```
This adopts the response structure only. No HTTP status mapping for the example error codes is approved. Error code values and status mappings remain **PROPOSED/UNRESOLVED**; clients should branch on stable codes, not localized messages.

## 2. Cloud interface catalogue

Python typing.Protocol boundaries are proposed at use-case seams. ORM sessions, FastAPI request objects, provider SDKs and framework exceptions do not cross them.

    class Authz(Protocol):
        async def authenticate(self, credential: str) -> Principal: ...
        async def authorize(self, principal: Principal, action: str,
                            tenant_id: UUID, establishment_id: UUID | None = None) -> None: ...

    class TenantEstablishments(Protocol):
        async def get_tenant(self, tenant_id: UUID) -> TenantView: ...
        async def create_establishment(self, actor: Principal, command: CreateEstablishment) -> EstablishmentView: ...
        async def list_establishments(self, actor: Principal, tenant_id: UUID) -> Sequence[EstablishmentView]: ...

    class PosIntegration(Protocol):
        async def ingest(self, integration_id: UUID, payload: bytes, idempotency_key: str) -> PosIngestResult: ...
        async def sync(self, integration_id: UUID, cursor: str | None) -> PosSyncResult: ...

    class CvEventIngestion(Protocol):
        async def ingest_batch(self, device: DevicePrincipal, events: Sequence[CvEventDto],
                               batch_id: UUID | None = None) -> IngestReceipt: ...

    class Reconciliation(Protocol):
        async def reconcile(self, establishment_id: UUID, service_date: str,
                            through: datetime, reason: str) -> ReconciliationRun: ...
        async def get_case(self, case_id: UUID, actor: Principal) -> ReconciliationCase: ...

    class Configuration(Protocol):
        async def get_device_config(self, box_id: UUID, known_version: str | None) -> ConfigSnapshot | None: ...
        async def update(self, actor: Principal, command: ConfigChange) -> ConfigSnapshot: ...

    class Audit(Protocol):
        async def append(self, record: AuditRecord) -> UUID: ...
        async def query(self, actor: Principal, query: AuditQuery) -> Sequence[AuditView]: ...

    class Notifications(Protocol):
        async def publish(self, notification: Notification) -> UUID: ...

    class Reporting(Protocol):
        async def run(self, actor: Principal, query: ReportQuery) -> ReportResult: ...

| Boundary and responsibility | Operations and DTOs | Errors; pre/postconditions | Idempotency, dependencies, implementation and test boundary |
|---|---|---|---|
| Authentication/authorization: establish principal and enforce tenant/site/action scope (R22, R24, R25, R35). | authenticate(credential) → Principal(subject, roles, tenant/site scopes); authorize(principal, action, tenant, site?) → None. | INVALID_CREDENTIAL, SESSION_EXPIRED, FORBIDDEN. Verified credential required; every protected operation checks scope; request IDs never override scope. | Read-only. Depends on identity adapter and tenant policy. Auth service + provider adapter. Fake-principal policy tests; integration tests for token validation and cross-tenant denial. |
| Tenant/establishment: provision scoped account/site/device relations (R22–R26). | get_tenant; create_establishment(CreateEstablishment(name, timezone, address?)); list_establishments → TenantView/EstablishmentView. | NOT_FOUND, FORBIDDEN, CONFLICT, VALIDATION_FAILED. Valid authorized parent required; created site belongs to one tenant, provisioning audited. | Request idempotency key; conflicting replay is IDEMPOTENCY_CONFLICT. Depends on authz, repository, audit. Fake ports and DB isolation/uniqueness tests. |
| POS integration: isolate provider formats, normalize and ingest/sync records (R5–R7, R12; P20–P25 details proposed). | ingest(integration, payload, key) → PosIngestResult; sync(integration, cursor?) → PosSyncResult. PosLine(source_id, order_id, created_at, updated_at?, quantity, unit_price: Decimal, currency, lifecycle); PosCoverage(synced_through?). | PROVIDER_UNAVAILABLE, AUTH_FAILED, INVALID_PROVIDER_DATA, UNSUPPORTED_CAPABILITY, CONFLICT. Active integration and validated provider payload; append-only source history; duplicate not duplicated. | Provider event ID/payload hash. Depends on connector, credential vault, repository, audit/queue. Provider fixture contract tests; fake-connector use-case tests; provider sandbox integration. Freshness and retry values P22/P23/P25 proposed. |
| CV ingestion: authenticate device, validate and durably accept TD17 observations (R14, R34, R36, R37; P27 limits proposed). | ingest_batch(device, events, batch_id?) → per-event accepted/duplicate/rejected. CvEventDto(schema_version, event_id, event_type=`HANDOVER_DETECTED`, tenant_id, establishment_id, box_id, camera_id, cv_class, confidence:number 0..1, quantity:integer >=1, detected_at:UTC ISO 8601, model_version, evidence?). | Candidate error outcomes and HTTP statuses are not approved. Authenticated device scope and TD17 schema checked; accepted event durable before ack; duplicate acknowledged. Missing-attribute rejection vs accepted `DATA_INCOMPLETE` follows TD17/R4/R34; unenumerated cases remain unresolved. | Stable event_id; replay safe. `batch_id`, configuration_version and envelope layout are PROPOSED. Depends on device auth, validator, event store, audit/metrics. Schema/fixture, dedupe and durability contract tests; DB acceptance tests. |
| Reconciliation: assign category and match POS/CV evidence; own business status/estimates in Cloud (R1–R4, R8–R13, R19–R20, R36). | reconcile(site, service_date, through, reason) → ReconciliationRun; get_case(id, actor). Run contains versions, outcome counts and completion time. | FORBIDDEN, NOT_FOUND, SOURCE_NOT_READY, INVALID_STATE, CONFLICT. Scope/input/config/eligibility gates checked; allocations, status/amount and audit refs committed consistently. | Deterministic run key from scope, source watermark and config versions; unique source allocation. Depends on POS, CV, config/menu/mapping, audit, transactions. Fixed-fixture rules tests; DB locking/uniqueness tests. Full algorithm and close/correction semantics unresolved (R8, F03–F05, F15). |
| Configuration: centrally version config and device assignment (R16–R18, R27–R29, R36). | get_device_config(device, known_version?) → snapshot or none; update(actor, ConfigChange) → ConfigSnapshot(version, scope, permitted settings, refs). | FORBIDDEN, NOT_FOUND, VALIDATION_FAILED, VERSION_CONFLICT, ARTIFACT_UNAVAILABLE. Authorized actor and compatible refs; immutable version and audit entry created. | Idempotency key/If-Match; optimistic concurrency. Depends on tenant/device/model registry/object storage/audit. Fake store tests and DB version/scope tests. P14–P19 dependent fields remain proposed. |
| Platform control and release administration (P28 PROPOSED; U19–U25 UNRESOLVED). | `set_feature_entitlement(actor, flag, tenant_or_establishment, state, idempotency_key)`; `configure_runtime(actor, scoped_config, expected_version)`; `register_release(actor, release_metadata, idempotency_key)`; `plan_or_pause_rollout(actor, rollout_id, action, idempotency_key)`; `rollback_release(actor, rollout_id, target_version, idempotency_key)`; `check_compatibility(component, contract_version, runtime_version)`. | Internal Control API with separate platform permissions; server derives and enforces tenant/site scope. Tenant users cannot reach platform operations. Dashboard cannot author/upload executable code or execute Cloud/Edge code. All operations and routes are **PROPOSED** and audited through the existing audit entity. | Idempotency keys are stable per command; replay of the same key/input returns the prior result, while conflicting reuse is rejected (behavior **PROPOSED**). Permission separation, audit, concurrency, compatibility, staged pause/rollback, and cross-tenant denial boundaries. |
| Audit: append immutable trace and enforce read scope (R25, R27, R33–R35). | append(AuditRecord(actor, action, target, time, correlation_id, before/after refs, reason?)); query(actor, AuditQuery). | FORBIDDEN, VALIDATION_FAILED, TEMPORARY_UNAVAILABLE. Authenticated actor/system identity; append-only, retrievable, secrets excluded. | Dedupe by audit/action ID. Durable audit store + authz. Test immutability, masking, scope; DB permissions and transaction coupling integration tests. |
| Notifications: deliver eligible alerts without owning reconciliation state (R32, R38). | publish(Notification(id, recipient_scope, kind, subject_id, occurred_at, payload_ref)). | FORBIDDEN, INVALID_RECIPIENT, TEMPORARY_UNAVAILABLE. Source committed and recipient resolved; notification state distinct from anomaly state. | Dedupe on source+recipient+channel. Outbox, directory, channel adapter. Fake channel tests; outbox/retry integration. Channel/SLA unresolved. |
| Reporting: scoped dashboard/history read models (R21, R33). | run(actor, ReportQuery(sites, range, dimensions, cursor?)) → ReportResult(rows, generated_at, next_cursor?). | FORBIDDEN, VALIDATION_FAILED, RANGE_TOO_LARGE, TEMPORARY_UNAVAILABLE. Scope/range validated; estimates labeled estimates. | Same snapshot/watermark repeatable. Depends on reconciliation read models/authz/export adapter. Fixture semantics and DB aggregation/scope tests. Correction/snapshot behavior unresolved. |

DTO examples are illustrative, not a requirement to create a class for every row.

## 3. Edge interfaces and lifecycle

The following Rust trait boundaries are proposed. Use traits at meaningful substitution/lifecycle/async seams; keep stable internals concrete. Shared Tokio tasks require Send + Sync only when actually shared. GStreamer and ONNX blocking work must use bounded worker threads or spawn_blocking, not occupy the cooperative async executor.

    #[async_trait]
    trait CameraSource: Send {
        async fn next_frame(&mut self, cancel: CancellationToken) -> Result<Option<Frame>, ComponentError>;
        async fn health(&self) -> SourceHealth;
        async fn close(&mut self) -> Result<(), ComponentError>;
    }

    #[async_trait]
    trait VideoPipeline: Send + Sync {
        async fn run(&self, camera: CameraId, frames: Receiver<Frame>,
                     detections: Sender<Detection>, cancel: CancellationToken) -> Result<(), ComponentError>;
    }

    trait InferenceEngine: Send + Sync {
        fn infer(&self, input: &PreprocessedFrame) -> Result<Vec<RawDetection>, ComponentError>;
    }

    trait ObjectTracker: Send {
        fn update(&mut self, detections: Vec<RawDetection>, at: EventTime) -> Result<Vec<TrackedObject>, ComponentError>;
        fn reset(&mut self, reason: TrackerResetReason);
    }

    #[async_trait]
    trait EventPublisher: Send + Sync {
        async fn publish(&self, event: CvEvent) -> Result<PublishOutcome, ComponentError>;
    }

    #[async_trait]
    trait LocalEventStore: Send + Sync {
        async fn append(&self, event: &CvEvent) -> Result<StoreOutcome, ComponentError>;
        async fn pending(&self, limit: usize) -> Result<Vec<CvEvent>, ComponentError>;
        async fn acknowledge(&self, ids: &[EventId]) -> Result<(), ComponentError>;
    }

    #[async_trait]
    trait CloudSyncClient: Send + Sync {
        async fn upload(&self, batch: EventBatch) -> Result<UploadReceipt, ComponentError>;
        async fn fetch_config(&self, current: Option<&ConfigVersion>) -> Result<Option<ConfigSnapshot>, ComponentError>;
        async fn report_health(&self, health: DeviceHealth) -> Result<(), ComponentError>;
    }

    #[async_trait]
    trait DeviceHealthMonitor: Send + Sync {
        async fn snapshot(&self) -> Result<DeviceHealth, ComponentError>;
        async fn run(&self, sink: Sender<DeviceHealth>, cancel: CancellationToken) -> Result<(), ComponentError>;
    }

Inference is synchronous intentionally; schedule CPU/GPU work away from reactor threads. CameraSource exclusively owns its stream. A supervisor owns one source and pipeline task per camera, cancels and joins on shutdown. Frames are owned or immutable reference-counted buffers; no borrow outlives callback. Per-camera tracker state is exclusively owned by its task. Shared inference sessions must declare runtime thread-safety and serialize if required by the binding.

LocalEventStore append commits before upload eligibility. EventPublisher composes durable append with a sync wakeup; Cloud outage never drops an event. Ack only explicit accepted/duplicate IDs; rejected records remain inspectable/quarantined, not silently deleted. Retries are cancellable and bounded. Shutdown stops capture, drains bounded channels to a deadline, flushes durable state and closes camera/model/database handles. Cancellation is normal control flow; errors identify component and retryability and update health. Edge never does POS matching, commercial category mapping, anomaly classification or financial calculation.

| Component | Contract, ownership and lifecycle | Error/resource behavior | Test boundary |
|---|---|---|---|
| CameraSource | Own one RTSP pipeline/decoder, yield timestamped frames; credentials stay in secure local config. | Distinguish reconnectable I/O from end-of-stream; close releases GStreamer. | Fake frames; hardware/site integration. |
| VideoPipeline | Concrete per-camera orchestration; bounded sampling/preprocess channels. | Backpressure/drop policy explicit and metered; cancellation joins children. | Synthetic frames; GStreamer integration. |
| InferenceEngine | Own/share model session and preprocessing metadata/version. | Incompatibility/inference error surfaced; isolate expensive calls; validate replacement before swap. | Fake output; ONNX/device benchmarks. |
| ObjectTracker | Stateful per-camera, exclusively owned. | Reset on discontinuity/config change; never mutate persisted event. | Deterministic pure tests. |
| EventPublisher | Convert tracks to versioned observation; durable append before network hint. | Stable event ID across retry; store failure is publication failure and health fault. | Fake store/client; schema contract. |
| LocalEventStore | SQLite/SQLx adapter, immutable event and sync state transactionally. | Surface full disk/corruption; never evict unacked events. | Memory substitute; SQLite reopen/crash/migration. |
| CloudSyncClient | Reqwest/TLS/device auth and HTTP serialization adapter. | Auth errors stop/refresh; transient retry; schema errors surfaced. | Mock HTTP; staging contract. |
| DeviceHealthMonitor | Aggregate camera, disk, queue, runtime and sync state. | Operational health only, not business anomaly status. | Fake sources/clock; failure injection. |
| EdgeUpdater (**PROPOSED**) | Verify the downloaded package before installation; install alongside the active version; retain the previous version; run a health check after switch; automatically roll back on failed validation/degradation; report update status to Cloud. | Uses the existing authenticated/versioned Device API. Checksum/signature verification follows TD15; signing scheme remains **UNRESOLVED** (U24). Do not allow an update to bypass compatibility checks. | Package integrity failures, install/health failure, rollback result, status report, and restart/recovery contract checks. |

## 4. Cloud–Edge wire contracts

Approved requirements: REST over HTTPS/TLS and JSON, unique event IDs, versioned contracts, idempotent sync, authenticated device, tenant/site/camera/model identity, Edge offline persistence, Cloud-owned config/reconciliation (R34, R36–R38, TD12–TD17). Paths, exact DTO fields, bearer mechanism, batch limits, cursor, retry schedule, command envelope and exact errors below are PROPOSED. P27 values are not approved.

| Flow | Proposed transport and payload | Auth, retry, idempotency |
|---|---|---|
| Device authentication | POST /api/v1/devices/session over HTTPS; exchange provisioned credential for short-lived scoped token and rotation material. | Cloud binds identity to tenant/site. Re-auth expiry; revocation/rotation mechanics need security review. Never log tokens. |
| Configuration sync | GET /api/v1/devices/{id}/config?known_version=...; immutable snapshot or 204, optional ETag. | Device token; bounded exponential backoff with jitter proposed. Version makes fetch repeatable; separately report applied version. Cloud authoritative. |
| CV ingestion | TD12 `POST /api/edge/v1/events`; payload/envelope layout remains **PROPOSED**. TD17 event fields: schema_version, event_id, event_type=`HANDOVER_DETECTED`, tenant_id, establishment_id, box_id, camera_id, cv_class, numeric confidence [0,1], integer quantity >=1, UTC ISO 8601 detected_at, model_version, optional evidence. No commercial category. | Device authentication, per-event dedupe; receipt outcomes accepted/duplicate/rejected (TD17). `batch_id`, configuration_version and envelope layout remain **PROPOSED**. Batch atomicity/limits remain unresolved; P27 limits proposed. |
| Health | PUT /api/v1/devices/{id}/health with observed time, runtime, queue depth, disk and camera status. | Device token; upsert by device+sequence/time; stale observation cannot regress current health. Cadence/threshold unresolved, P18 proposed. |
| Commands | Proposed long-poll GET /commands?after=cursor and POST /commands/{id}/ack with accepted/running/succeeded/failed. | Device token; command ID dedupe; ack idempotent; expiry bounded. Missing ack never implies destructive action. Transport/allowlist proposed. |
| Offline queue | Send oldest durable pending IDs in bounded batches; validate receipt then mark ack transactionally and persist cursor. | At-least-once delivery, idempotent Cloud acceptance. Never delete on timeout/restart/partial receipt. Backoff, capacity, retention and poison-event policy unresolved; R37/F11. |

Use explicit schema/media version. Add optional fields compatibly within major version; reject unknown required major schema with UNSUPPORTED_SCHEMA; breaking change gets new major and deprecation period. Cloud supports deployed Edge versions during rollout; support window unresolved. Event and receipt times stay distinct. JSON is the approved starting serialization; additional compression/signing is unspecified.

For controlled releases (P28 PROPOSED), Cloud must continue to accept every older Edge contract/runtime version that remains supported while a staged rollout proceeds. A newer Cloud release must not require an Edge update before the corresponding Edge rollout completes. Compatibility is checked before Edge applies an update. Reuse the existing versioned configuration delivery; no payload or second configuration channel is defined here. Support window and release channel names remain UNRESOLVED (U20).

## 5. Frontend–backend contracts

TypeScript is transport/typed serialization, not a second domain layer. Derive request/response types from Cloud OpenAPI where practical. UX checks may aid entry, but server validation and authorization decide. Reconciliation, status transitions and financial calculations remain Cloud-only.

| Surface | Boundary | Proposed routes |
|---|---|---|
| Business API | Tenant manager, scoped site dashboard/reports/cases/menu and permitted configuration. | /api/v1/business/establishments/{id}/summary, /cases, /reports, /menu. |
| Control API | SuperAdmin tenant/device/POS/model/config/health and P28 release administration; server permission enforcement regardless of UI. All following routes are **PROPOSED**. | Existing: `/api/v1/control/tenants`, `/devices`, `/integrations`, `/models`, `/audit`. Runtime configuration: `PATCH /api/v1/control/runtime-configurations/{scope_id}`. Feature entitlements: `GET/PUT /api/v1/control/feature-entitlements/{flag_key}`. Releases: `GET/POST /api/v1/control/releases`. Rollout planning/pause: `POST /api/v1/control/rollouts`, `PATCH /api/v1/control/rollouts/{rollout_id}`. Rollback: `POST /api/v1/control/rollouts/{rollout_id}/rollback`. Compatibility: `GET /api/v1/control/compatibility?component=...&contract_version=...&runtime_version=...`. |
| Device API | Machine-only credential audience/scope, separate from human session. | /api/v1/devices/... |

A proposed typed ApiClient owns base URL, auth attachment, correlation ID, JSON decoding, abort/timeout and common errors. Features call typed functions; components do not construct auth headers or parse raw HTTP. HttpOnly cookie is a proposed human session boundary where deployment supports it; token storage/CSRF choice unresolved. Refresh/logout/401 centralized. Never put device credentials in browser state.

Pydantic validates requests; responses are explicit DTOs, not ORM entities. Error envelope from §1; dates ISO-8601 UTC; decimal encoding follows contract (P21 proposed). Pagination/filters bounded server-side. API v1 additive; breaking changes use new major and a deprecation period (duration unresolved). Return 404 for absent or inaccessible resources when needed to prevent cross-tenant existence leaks.

## 6. Component responsibility matrix

| Component | Owns | Must not own | Primary interfaces |
|---|---|---|---|
| Web frontend | Rendering, interaction state, typed API client | Authorization truth, reconciliation, financial logic, durable decisions | Business/Control APIs |
| Cloud API/application | Authz orchestration, tenant lifecycle, use-case transactions/config authority | Camera acquisition, inference, provider parsing in domain | Use-case protocols, HTTP adapters |
| POS adapter/worker | Provider auth/API, polling/webhooks, normalization/cursor | Matching and anomaly decisions | PosIntegration, provider SDK |
| Reconciliation domain | Category assignment, eligibility, matching and business lifecycle in Cloud | Provider calls, HTTP/DB/Redis detail, CV inference | Reconciliation and repository/audit ports |
| Config/model modules | Versioned central config and artifact metadata | Local camera execution | Configuration/storage ports |
| Audit/notification/report modules | Trace, delivery requests, scoped read models | Changing source state outside owning use case | Audit/Notifications/Reporting |
| Edge runtime | Local camera/video/inference/tracking, durable observation queue, sync/health | POS reads, business category mapping, reconciliation/anomaly/financial rules | Rust ports, Device API |
| Infrastructure adapters | HTTP, SQL, SQLite, Redis, object storage, provider SDK, OS/GStreamer | Domain decisions | Implement owned ports |

## 7. Dependency and ownership rules

1. Dependencies point inward: UI/transport and infrastructure adapters depend on application/domain contracts; domain does not import FastAPI, SQLAlchemy, Redis, Reqwest, provider SDKs or React.
2. POS connectors implement the POS port and do not invoke reconciliation. Application use case coordinates persistence, audit and queued work.
3. Reconciliation is a Cloud domain responsibility. Edge observes/counts; it cannot assign commercial categories or decide POS mismatch.
4. Cloud application boundaries and repository constraints enforce tenant scope. No frontend-to-database or Edge-to-PostgreSQL path.
5. The consumer/application domain owns port semantics. Adapters translate external formats/errors and do not leak vendor types.
6. Use transactional outbox where a committed write must reliably trigger async work. Redis is not sole durable business event storage (TD5).
7. Keep modules in-process until measured deployment/scaling/security need justifies separation. No microservices implied.
8. Test substitution with narrow fakes at use-case seams, adapter contract tests and targeted DB/device/provider integration tests. Do not interface simple values or stable algorithms without a substitution need.
9. Extension points: POS connector; validated inference/model adapter; notification channel; transport adapter. Extensions retain tenant scope, identity, audit and version rules.

## 8. Requirements traceability

| Contract area | Existing approved trace | Proposal/unresolved links |
|---|---|---|
| Authz, tenant/site | R22–R26, R35 | Session mechanism; P26 admin details |
| POS and reconciliation | R1–R13, R19–R21, R34 | P20–P25/P21 schema; F03–F10, F13, F15 |
| CV ingestion and Edge | R14–R18, R34, R36–R38 | P16/P18/P19/P27; F02/F07/F12/F14 |
| Config, audit, notifications | R27, R32–R35, R16–R18 | P14–P19/P26; F01/F05/F11 |
| Reporting and frontend | R21–R26, R30–R33 | Session, pagination, deprecation choices |
| Offline sync, health, commands | R34–R38, TD12–TD18, TD31–TD32 | P18/P22/P23/P25/P27; queue and command policy |
| Platform control and releases | No new approved rule; SuperAdmin/tenant boundary remains R24–R25 and audit remains R33 | P28 PROPOSED; U19–U25 UNRESOLVED; §16 of the master technical design specification |
| Dependency architecture | Approved Python/Rust split, R36, TD1–TD18, ADR-EDGE-002 | Concrete module and adapter signatures proposed |

R1–R39 and TD1–TD32 inventories remain in the governing spec. P1–P27 status unchanged; P14–P27 remain PROPOSED. P28 is a separate architecture proposal and does not amend the governing inventory.

## 9. Unresolved architecture decisions

| ID | Decision needed | Impact/status |
|---|---|---|
| A01 | Human session mechanism, cookie/token storage and CSRF policy. | Frontend auth; options proposed. |
| A02 | Approve event/POS schemas, decimal encoding, batch atomicity, limits and schema compatibility window. | P21/P27 unresolved. |
| A03 | Device provisioning, credential rotation/revocation and token lifetime. | Security operations; exact mechanics proposed. |
| A04 | Command transport, allowlist, expiry and retry. | Proposed GET/ack not approved. |
| A05 | Health cadence, outage thresholds, partial camera coverage/recovery. | R10/R18, P18, F07. |
| A06 | Queue size/retention, disk-full and poison-event policy. | Offline reliability/privacy, F11. |
| A07 | Cloud/Edge compatibility and deprecation window. | Staged deployment. |
| A08 | Outbox/locking strategy after matching allocation semantics decided. | Atomic audit/no double allocation, F03–F05. |
| A09 | Confirmed-anomaly close/correction/replay and config version snapshot. | History correctness, F05/F15. |
| A10 | Notification channels/guarantees and report snapshot/correction behavior. | Delivery and analytics. |
| A11 | POS Hub, connector capabilities, freshness, retries and retention. | P20–P26 remain proposed. |
| A12 | Whether modules require separate deployment after scale/security evidence. | Current modular deployment is proposed; no microservices mandated. |
| U19 | See the technical design specification §12, U19. | `release.rollout`; P28 proposal. |
| U20 | See the technical design specification §12, U20. | Release registry/rollout compatibility; P28 proposal. |
| U21 | See the technical design specification §12, U21. | Feature flag and entitlement defaults; P28 proposal. |
| U22 | See the technical design specification §12, U22. | Release/configuration rollback and database changes; P28 proposal. |
| U23 | See the technical design specification §12, U23. | Release and artifact lifecycle; P28 proposal. |
| U24 | See the technical design specification §12, U24. | Edge artifact verification; TD15/P28. |
| U25 | See the technical design specification §12, U25. | Platform permissions and Control API; P28 proposal. |
