# RADA Coffee V3 — Technical Design Specification

**Task:** ARCH-DESIGN-002
**Status:** PROPOSED technical design; it does not amend or approve business rules, P-items, or unresolved decisions.
**Governing source:** [`RADA_COFFEE_FINAL_BUSINESS_RULES_V3.7.md`](../../references/RADA_COFFEE_FINAL_BUSINESS_RULES_V3.7.md). The filename says V3.7 while the document title/baseline says V3.6-R1 (dated 2026-12-16); this source-version mismatch is reported and not resolved here.
**Scope:** Logical database, Cloud and Edge interfaces, communication contracts, security, traceability, and validation guidance. No application implementation is specified here as already deployed.

## Contents

1. [Purpose, authority, and status](#1-purpose-authority-and-status)
2. [System architecture and responsibilities](#2-system-architecture-and-responsibilities)
3. [Database architecture](#3-database-architecture)
4. [Logical data model and proposed data dictionary](#4-logical-data-model-and-proposed-data-dictionary)
5. [Tenant isolation, security, and lifecycle](#5-tenant-isolation-security-and-lifecycle)
6. [Cloud modular-monolith interfaces](#6-cloud-modular-monolith-interfaces)
7. [Edge runtime interfaces](#7-edge-runtime-interfaces)
8. [Cloud–Edge contracts](#8-cloudedge-contracts)
9. [Frontend–backend contracts](#9-frontendbackend-contracts)
10. [Versioning and compatibility](#10-versioning-and-compatibility)
11. [Reliability, security, and observability](#11-reliability-security-and-observability)
12. [Unresolved decisions](#12-unresolved-decisions)
13. [Requirements traceability](#13-requirements-traceability)
14. [Test and validation boundaries](#14-test-and-validation-boundaries)
15. [Source inventory and known gaps](#15-source-inventory-and-known-gaps)
16. [Platform control plane and controlled releases — PROPOSED](#16-platform-control-plane-and-controlled-releases--proposed)

## 1. Purpose, authority, and status

This document is a common engineering reference for the Web, Cloud, Edge, database, and QA workstreams. The controlled business specification remains authoritative. Where it is silent, this document proposes a technical shape and labels it **PROPOSED**; it does not settle the business outcome. Existing identifiers are preserved exactly: R1–R39, TD1–TD32, P1–P27, ADR-EDGE-002, and F01–F16.

Status labels apply to individual design statements:

| Status | Meaning here |
|---|---|
| **APPROVED** | Explicitly established by the controlled specification or recorded decision, within its stated scope. |
| **PROPOSED** | A recommended technical design requiring review; no authority follows from this document's existence. |
| **UNRESOLVED** | Required behavior or governing choice is missing, ambiguous, or contradictory. |
| **DEFERRED** | Explicitly postponed by an authoritative source. |
| **NOT APPLICABLE** | Outside current product scope. |

The approved direction includes a Python/FastAPI/PostgreSQL Cloud, Rust/Tokio/GStreamer/ONNX Runtime/SQLite Edge, Next.js/TypeScript Web, Cloud-owned commercial logic and reconciliation, POS as financial source of truth, authenticated versioned REST/HTTPS/JSON Cloud–Edge communication, durable offline Edge events, and ADR-EDGE-002's shared inference direction. It does not approve every route, field, schema, persistence mapping, timeout, scheduler, retention policy, or capacity claim.

## 2. System architecture and responsibilities

### 2.1 Context and ownership

| Component | Responsibility and data authority | Status/source |
|---|---|---|
| Web (`apps/web`) | Presentation and interaction state for Business and Control audiences; typed API use. No authorization truth, reconciliation, or financial calculation. | APPROVED, architecture baseline; R21–R25, R30–R33 |
| Cloud (`services/cloud-api`) | Authentication/authorization, tenant and site scope, POS connectivity, canonical configuration, product/category mapping, all commercial rules, reconciliation, anomaly classification, financial estimates, audit, notification coordination, reports, device/model management. | APPROVED, R1–R39; TD baseline |
| Edge (`services/edge-runtime`) | Local camera RTSP acquisition, video pipeline, inference, per-camera tracking, camera observations, durable local queue, synchronization, model/runtime lifecycle, health. No POS access or commercial classification. | APPROVED, R14–R18, R36–R38, ADR-EDGE-002 |
| POS provider | Financial sale/order source. Provider-specific data is normalized behind Cloud adapters; unavailable data is never inferred. | APPROVED principle, R5–R7 |
| PostgreSQL | Cloud relational system of record. Private network only. | APPROVED technology/direction, TD4 |
| SQLite | Edge durable local event/sync store. | APPROVED technology/direction, TD17, R37 |
| Background worker | Cloud capability for asynchronous work in the modular monolith. Exact runner, broker, scheduling, and deployment mechanics are not prescribed here. | APPROVED capability, implementation details PROPOSED; architecture baseline, TD3/TD5 references |

### 2.2 Cloud modular monolith

Modules are in-process packages with explicit ownership and ports at meaningful substitution or lifecycle seams. They are not independent deployables by default. A background-worker process may execute asynchronous work against Cloud application modules, but job infrastructure and scheduling policy require a separate decision. TD3 includes Redis in the documented Docker Compose service direction, and TD5 limits it to transient coordination/cache rather than durable financial/event storage. This does not select a particular worker queue or require every module to use Redis. Microservices and Kubernetes are **NOT APPLICABLE** to this design baseline absent measured justification and approval.

### 2.3 Edge inference direction

ADR-EDGE-002 is **APPROVED — architectural direction**: independent camera acquisition/pipelines/tracker state, one shared ONNX Runtime session/model initially, centralized inference scheduling, bounded queues and initial one in-flight request. The initial two-camera target is a benchmark target, not a measured capacity guarantee. Round-robin remains **PROPOSED**. Additional concurrency requires reproducible benchmark evidence. ONNX opset, preprocessing/postprocessing compatibility, conversion toolchain, supported hardware matrix, and `.engine` support remain **UNRESOLVED**.

## 3. Database architecture

### 3.1 Logical ownership and schema proposal

PostgreSQL is the Cloud relational system of record; SQLAlchemy is the specified Cloud persistence technology. The following logical schema namespaces and physical table decomposition are **PROPOSED**. A single PostgreSQL database with namespaced tables is sufficient; separate database/schema-per-tenant is not required and could complicate shared reporting. Proposed namespaces:

| Namespace | Owning module | Example data |
|---|---|---|
| `identity` | Identity | users, credentials, sessions, roles, permissions, support grants |
| `org` | Tenancy | tenants, establishments, memberships, manager site assignments |
| `device` | Device/config | Edge Boxes, cameras, protected credential references, config versions, sync and health |
| `catalog` | POS/menu | POS integration metadata, product/catalog history, category and composition mapping |
| `source` | Ingestion | immutable/traceable POS source records and CV observations, deduplication keys |
| `recon` | Reconciliation | runs, candidate links/allocations, cases/anomalies, review history, evidence refs |
| `ops` | Platform operations | audit, notification state, worker records/outbox, delivery/operational errors |

Schema namespaces are not security boundaries by themselves. Every tenant-owned record needs a tenant relationship; establishment-owned records also carry establishment scope. Physical table split, schema naming, partitioning, and whether source data is fully normalized or retains encrypted/raw payload references are **PROPOSED** pending query, privacy, and retention decisions.

### 3.2 Relational, transaction, and migration principles

**APPROVED constraints:** use transactions for coupled writes; preserve external/source identifiers and historical integrity; use migrations; audit coupled to changes; stable idempotency; scope access by authorized tenant/site; use exact decimal types for financial values. **PROPOSED implementation:** UUID primary keys; composite `(tenant_id, id)` unique keys and foreign keys on tenant-owned relationships; UTC `TIMESTAMPTZ`; explicit source IDs and uniqueness constraints; SQLAlchemy unit-of-work boundaries. Foreign keys should use `RESTRICT` for referenced historical catalog/configuration records and avoid cascading deletion of financial or audit history. Physical delete behavior needs retention/legal policy approval.

Each application command runs within a clearly scoped transaction. POS/CV ingestion commits accepted source data and deduplication result before acknowledging it. Reconciliation should commit run result, allocation/case changes, audit and a durable notification/work signal atomically where these are coupled. This transaction shape is **PROPOSED**; exact locking/serialization depends on unresolved competing allocation semantics (F04). External API calls and notification delivery must not occur while holding database transactions open.

Migration policy: versioned forward migrations, reviewed SQLAlchemy metadata/migration alignment, additive expand/migrate/contract for rolling compatibility, backup before production migration, and rollback plan based on forward correction rather than destructive down migration. Deployment/compatibility windows and exact migration tooling beyond SQLAlchemy are **PROPOSED**. Never rewrite history to apply a new business configuration retroactively (R19.2, R27, R31, R33).

### 3.3 Integrity, indexes, and query patterns

Required integrity includes unique source identity per integration/provider event, unique CV event identity per `(tenant_id,box_id,event_id)`, idempotent batch identity where used, tenant-consistent foreign keys, one durable allocation per source unit as eventually decided, audit append semantics, and immutable configuration/version references. Exact idempotency key scopes and POS update/void identity semantics remain **UNRESOLVED** where provider behavior or P21 applies.

Initial index candidates are **PROPOSED** and require `EXPLAIN (ANALYZE, BUFFERS)` validation against realistic volume:

| Query | Candidate index |
|---|---|
| Tenant/site-scoped records by time | `(tenant_id,establishment_id,created_at)` where those columns exist; POS/CV source time uses `source_created_at` / `detected_at` on their respective tables |
| POS lookup | `(tenant_id,establishment_id,integration_id,provider_ticket_id)` on `source.pos_ticket`; proposed line key `(tenant_id,ticket_id,provider_line_id,provider_revision)` on `source.pos_ticket_line` |
| CV ingestion dedupe | Unique `(tenant_id, box_id, event_id)`; pending sync index `(tenant_id, box_id, received_at)` if queue status is stored in Cloud |
| Reconciliation pending work | `(tenant_id,establishment_id,service_date,reconciliation_status)` on `recon.case` |
| Audit retrieval | `(tenant_id,occurred_at DESC)` and `(tenant_id,actor_id,occurred_at DESC)` on `ops.audit_event`; platform rows use separate partial indexes |
| Device/config lookup | `(tenant_id,establishment_id,id)` on `device.edge_box`; configuration indexes use declared `tenant_id,scope,establishment_id,version` columns |

Do not add indexes without write cost/storage evaluation. Partitioning is **UNRESOLVED/NOT SELECTED** until volume and retention are known.

## 4. Logical data model and proposed data dictionary

### 4.1 Entity design rules

The entities below are a candidate logical model, not a mandate to create one table for each. Every field and physical type in this section is **PROPOSED** unless explicitly marked as an approved semantic constraint. `UUID` is proposed as internal key; provider IDs remain strings because provider formats vary. All timestamps are `TIMESTAMPTZ` stored in UTC; event/source time and receipt time are separate. Monetary values use `NUMERIC(p,s)` selected to fit provider precision, never floating point; currency is an explicit ISO 4217 code alongside values. MAD is the stated default business currency, not a universal storage restriction (R19, R27). JSONB is limited to validated, versioned extension/provider metadata and never substitutes for fields used in authorization, joins, constraints, or financial calculations.

For compactness, dictionary rows use: **Field: PostgreSQL type; nullability; key/constraint; scope; lifecycle; status/source.** Every schema/table/column/key/index, composite foreign key, and RLS shape below is **PROPOSED**. Scope is explicit: platform rows are shared reference/identity data; tenant rows belong to one tenant; establishment rows belong to one tenant and establishment. Every tenant-owned row MUST declare `tenant_id NOT NULL`; every establishment-owned row MUST declare both `tenant_id NOT NULL` and `establishment_id NOT NULL` in its table definition, including child/history rows. Each tenant/establishment row also declares its direct tenant-only FK to `org.tenant`; this remains present if a composite FK includes a nullable column. The scope audit below is normative for this proposed model and fills omitted scope columns in compact rows; a physical schema must make them explicit. Every tenant-owned parent declares the full key `UNIQUE(tenant_id,id)`; every establishment-owned parent declares both `UNIQUE(tenant_id,id)` and, where establishment-scoped child references require it, `UNIQUE(tenant_id,establishment_id,id)`. The tenant root uses `tenant_id` as its primary key. These are full unique constraints usable by foreign keys. Partial unique indexes are only for business uniqueness and must never be foreign-key targets. For a parent with platform-wide and tenant-owned rows, children use two nullable scope-specific FK columns and a CHECK: exactly one is set when the reference is required; optional references allow both unset or exactly one set. Tenant-scoped child rows retain a separate tenant-only FK whenever a composite FK contains a nullable column. RLS is enabled on tenant/establishment-owned tables: tenant policy checks trusted transaction-local tenant context, and establishment policy also checks trusted authorized-establishment context. Context is set only by authenticated server code, never caller-controlled SQL/session values. Platform rows have no tenant RLS and use restricted platform roles. Nullable tenant IDs are limited to explicitly documented platform-wide variants, never a tenant security shortcut. `—` denotes platform scope; `T` tenant; `E` establishment. UUID keys, DDL and policy details remain **PROPOSED**.

Unique constraints with nullable columns require explicit NULL semantics. Where NULL means “not applicable” or “not identified”, use a partial unique index for rows with a value and do not let NULL imply equality. Where NULL represents a distinct platform-wide variant that must be unique, use `NULLS NOT DISTINCT` or split platform and tenant variants. PostgreSQL supports `NULLS NOT DISTINCT` from version 15; on older supported versions use partial indexes or separate tables. PostgreSQL version is not established, so all such index choices remain **PROPOSED** and version-dependent.

### 4.2 Identity and organization

| Entity | Proposed attributes (type; nullability; key/constraint; scope; lifecycle; status/source) |
|---|---|
| `identity.user` | `id UUID NOT NULL PK`; `email CITEXT NOT NULL UNIQUE`; `display_name TEXT NOT NULL`; `status TEXT NOT NULL CHECK`; `created_at TIMESTAMPTZ NOT NULL`; `updated_at TIMESTAMPTZ NOT NULL`. Scope is platform identity; deactivate, do not erase until retention policy. APPROVED role/auth semantics R24–R25; fields PROPOSED. |
| `identity.password_credential` | `user_id UUID PK/FK`; `password_hash TEXT NOT NULL`; `changed_at TIMESTAMPTZ NOT NULL`; `disabled_at TIMESTAMPTZ NULL`. Platform identity-owned; no tenant column. No plaintext/password logging. Secret lifecycle/algorithm delegated to reviewed identity adapter. APPROVED hash requirement R24.1/R35; table PROPOSED. |
| `identity.authenticator` | `id UUID PK`; `user_id UUID FK`; `kind TEXT NOT NULL`; `protected_secret_ref TEXT NULL`; `verified_at TIMESTAMPTZ NULL`; `revoked_at TIMESTAMPTZ NULL`. Scope by user; encrypted secret material external/protected. MFA required for SUPER_ADMIN and MANAGER (R24.1); exact mechanism UNRESOLVED. |
| `identity.session` | `id UUID PK`; `user_id UUID FK`; `issued_at TIMESTAMPTZ`; `expires_at TIMESTAMPTZ`; `revoked_at TIMESTAMPTZ NULL`; `credential_hash TEXT NOT NULL UNIQUE`; `metadata JSONB NULL`. Platform identity-owned and scoped by user FK. Expire/revoke, no raw token storage. Session mechanism PROPOSED/UNRESOLVED. |
| `identity.role` | `code TEXT PK`; `name TEXT NOT NULL`; `status TEXT NOT NULL`. Seeded role identifiers include `SUPER_ADMIN`, `MANAGER`; OWNER/STAFF deferred beyond MVP (spec §2/R24). Proposed fields. |
| `identity.permission` | `code TEXT PK`; `description TEXT NOT NULL`. Permission catalog is implementation detail; server-side authorization APPROVED R24/R25. |
| `identity.role_permission` | `role_code TEXT FK`; `permission_code TEXT FK`; composite PK. Platform scope; lifecycle through reviewed migration. Detailed RBAC matrix PROPOSED. |
| `org.tenant` | `tenant_id UUID PK`; `name TEXT NOT NULL`; `status TEXT NOT NULL`; `created_at TIMESTAMPTZ`; `updated_at TIMESTAMPTZ`. Tenant root carries its own scope key; tenant RLS compares it with trusted authorized tenant context. Account state separate from site operational state (R23.1). No deletion policy specified. |
| `org.establishment` | `id UUID PK`; `tenant_id UUID NOT NULL FK`; `name TEXT NOT NULL`; `timezone TEXT NOT NULL`; `status TEXT NOT NULL`; `created_at TIMESTAMPTZ`; `updated_at TIMESTAMPTZ`; `UNIQUE(tenant_id,id)`. Tenant-owned; service configuration and history retained. Establishment-specific scope APPROVED R23.2; field representation PROPOSED. |
| `org.membership` | `id UUID PK`; `tenant_id UUID NOT NULL FK`; `user_id UUID NOT NULL FK`; `role_code TEXT NOT NULL FK`; `status TEXT NOT NULL`; `created_at TIMESTAMPTZ NOT NULL`; `UNIQUE(tenant_id,id)`; unique `(tenant_id,user_id,role_code)`. Tenant-owned; RLS by tenant. |
| `org.membership_establishment` | `tenant_id UUID NOT NULL`; `membership_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; composite PK and composite tenant-consistent FKs to membership and establishment. Establishment-owned; RLS by tenant/site. Site assignment required for manager scope R24.2; change audited. |
| `org.support_access_grant` | Candidate only: `id UUID PK`; `tenant_id UUID NOT NULL FK`; `grantee_user_id UUID FK`; `scope TEXT`; `reason TEXT`; `granted_by UUID FK`; `expires_at TIMESTAMPTZ`; `revoked_at TIMESTAMPTZ NULL`. Tenant-owned; tenant RLS and composite tenant FK; `scope` is an explicit proposed field. Evidence access limited to support and logged (R25); formal grant workflow **UNRESOLVED**. |

### 4.3 Device and configuration

| Entity | Proposed attributes (type; nullability; key/constraint; scope; lifecycle; status/source) |
|---|---|
| `device.edge_box` | `id UUID PK`; `tenant_id UUID NOT NULL FK`; `establishment_id UUID NOT NULL`; `status TEXT CHECK`; `runtime_version TEXT NULL`; `paired_at TIMESTAMPTZ NULL`; `revoked_at TIMESTAMPTZ NULL`; `created_at TIMESTAMPTZ NOT NULL`; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)` for composite child FKs; composite FK `(tenant_id,establishment_id)` to organization. Establishment-owned; RLS by tenant and authorized establishment. One establishment ownership and Cloud-authenticated device identity APPROVED R36.3/TD13; fields PROPOSED. |
| `device.credential` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `box_id UUID NOT NULL`; `secret_ref TEXT NOT NULL`; `created_at TIMESTAMPTZ NOT NULL`; `expires_at TIMESTAMPTZ NULL`; `revoked_at TIMESTAMPTZ NULL`; `last_rotated_at TIMESTAMPTZ NULL`; composite FK `(tenant_id,establishment_id,box_id)` to edge_box `(tenant_id,establishment_id,id)`. Establishment-owned, RLS by tenant/site. Secret itself encrypted/protected; no secret in API response/log. Credential mechanism/expiry UNRESOLVED; scoped/revocable requirement APPROVED R35. |
| `device.camera` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `box_id UUID NOT NULL`; `name TEXT NOT NULL`; `location TEXT NULL`; `endpoint_secret_ref TEXT NOT NULL`; `status TEXT NOT NULL`; `created_at TIMESTAMPTZ NOT NULL`; `updated_at TIMESTAMPTZ NOT NULL`; composite FK `(tenant_id,establishment_id,box_id)` to edge_box. Establishment-owned, RLS by tenant/site. Camera only connects through local Edge; RTSP credentials protected APPROVED R16.2. |
| `device.detection_zone` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `camera_id UUID NOT NULL`; `tenant_config_version_id UUID NULL`; `establishment_config_version_id UUID NULL`; CHECK exactly one config reference is set; `geometry JSONB NOT NULL`; `created_at TIMESTAMPTZ`; `retired_at TIMESTAMPTZ NULL`; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; composite tenant/site FK to camera; config FKs use full `(tenant_id,id)` or `(tenant_id,establishment_id,id)` keys respectively. Keep direct tenant-only FK because config-reference columns are nullable. Establishment-owned; RLS by tenant/site. Geometry validated in application; coordinate convention/schema **PROPOSED**. |
| `device.configuration_version` | `id UUID PK`; `tenant_id UUID NOT NULL`; `scope TEXT NOT NULL CHECK(scope IN ('TENANT','ESTABLISHMENT'))`; `establishment_id UUID NULL`; `version BIGINT NOT NULL`; `schema_version TEXT NOT NULL`; `document JSONB NOT NULL`; `created_at TIMESTAMPTZ NOT NULL`; `created_by UUID NULL`; full parent keys `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; partial business-unique indexes `(tenant_id,version) WHERE scope='TENANT'` and `(tenant_id,establishment_id,version) WHERE scope='ESTABLISHMENT'`; check ties scope to establishment nullability. Child references use the tenant-only key for tenant-scope versions and the composite tenant/site key for establishment versions; where the nullable `establishment_id` participates in a composite FK, retain a separate tenant-only FK. Immutable versions; change audited; effective scope/inheritance unresolved F01. NULL `establishment_id` means explicitly tenant-wide scope, not unknown site. |
| `device.configuration_assignment` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `box_id UUID NOT NULL`; `tenant_config_version_id UUID NULL`; `establishment_config_version_id UUID NULL`; CHECK exactly one config reference is set; `assigned_at TIMESTAMPTZ NOT NULL`; `retired_at TIMESTAMPTZ NULL`; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; composite tenant/site FK to box; configuration FKs target full tenant or tenant/site parent keys respectively. Keep direct tenant-only FK because config-reference columns are nullable. Assignment history preserved; ownership/status APPROVED direction R16/R23/TD16; exact versioning PROPOSED. |
| `device.configuration_sync` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `box_id UUID NOT NULL`; `tenant_config_version_id UUID NULL`; `establishment_config_version_id UUID NULL`; CHECK exactly one config reference is set; `reported_at TIMESTAMPTZ NOT NULL`; `result TEXT NOT NULL`; `error_code TEXT NULL`; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; composite tenant/site FK to box; configuration FKs target full tenant or tenant/site parent keys respectively. Keep direct tenant-only FK because config-reference columns are nullable. Establishment-owned, RLS by tenant/site. Device-reported applied version is operational evidence; retry and acknowledgement contract PROPOSED. |
| `device.health_observation` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `box_id UUID NOT NULL`; `observed_at TIMESTAMPTZ NOT NULL`; `received_at TIMESTAMPTZ NOT NULL`; `payload JSONB NOT NULL`; `schema_version TEXT NOT NULL`; composite tenant/site FK to box. Establishment-owned, RLS by tenant/site. Append observations or maintain a projection; exact retention and health thresholds unresolved (TD8/R38). |
| `device.model_version` | `id UUID PK`; `tenant_id UUID NULL FK`; `model_code TEXT NOT NULL`; `version TEXT NOT NULL`; `artifact_ref TEXT NOT NULL`; `checksum TEXT NOT NULL`; `format TEXT NOT NULL`; `classes JSONB NOT NULL`; `runtime_compatibility JSONB NULL`; `status TEXT NOT NULL`; `created_at TIMESTAMPTZ NOT NULL`; `created_by UUID NULL FK`; full keys `UNIQUE(id)` (the PK) and `UNIQUE(tenant_id,id)`; partial indexes `(tenant_id,model_code,version) WHERE tenant_id IS NOT NULL` and `(model_code,version) WHERE tenant_id IS NULL` are business uniqueness only, never FK targets. NULL means platform-wide model, not unknown tenant. Child references use separate nullable `platform_model_version_id` and `tenant_model_version_id` FKs with a CHECK that exactly one is set; tenant-owned children also retain a separate tenant-only FK when the composite tenant/model FK contains nullable columns. Platform rows have restricted access; tenant rows have tenant RLS. Registry direction exists R17–R18; format, signature and validation details are PROPOSED/UNRESOLVED (P19/F02). |
| `device.model_assignment` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `box_id UUID NOT NULL`; `platform_model_version_id UUID NULL`; `tenant_model_version_id UUID NULL`; CHECK exactly one model-version reference is set; `assigned_at TIMESTAMPTZ NOT NULL`; `retired_at TIMESTAMPTZ NULL`; `assigned_by UUID NULL FK`; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; composite tenant/site FK to box; platform model FK to the full platform parent key and tenant model FK `(tenant_id,tenant_model_version_id)` to full `device.model_version(tenant_id,id)`. Keep a separate tenant-only FK to `org.tenant` because `tenant_model_version_id` is nullable. Assignment history retained. Inheritance/assignment scope unresolved F01; compatible model deployment is a readiness dependency (R17/R23). |
| `device.command` | Candidate command record: `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `box_id UUID NOT NULL`; `command_type TEXT NOT NULL`; `parameters JSONB NOT NULL`; `created_at TIMESTAMPTZ NOT NULL`; `expires_at TIMESTAMPTZ NULL`; `result_code TEXT NULL`; `completed_at TIMESTAMPTZ NULL`; composite tenant/site FK to box. Command direction exists TD12; allowlist, lifecycle, expiry, transport details unresolved/proposed. Never interpret missing acknowledgement as success. |

### 4.4 POS, menu, and source observations

| Entity | Proposed attributes (type; nullability; key/constraint; scope; lifecycle; status/source) |
|---|---|
| `catalog.pos_integration` | `id UUID PK`; `tenant_id UUID NOT NULL FK`; `establishment_id UUID NOT NULL FK`; `provider_code TEXT`; `status TEXT`; `credential_ref TEXT`; `created_at TIMESTAMPTZ`; `updated_at TIMESTAMPTZ`; `UNIQUE(tenant_id,establishment_id,id)` for child composite FKs. Establishment-owned, RLS by tenant/site; independent site/provider credentials and protected secrets APPROVED R6.1/R35; connector module/schema P20 PROPOSED. |
| `catalog.pos_provider` | Platform reference candidate: `code TEXT PK`; `display_name TEXT NOT NULL`; `connector_version TEXT NOT NULL`; `capabilities JSONB NOT NULL`; `status TEXT NOT NULL`. Provider registry direction is present in TD19–TD20 but remains PROPOSED under P20/P24; registry is platform-wide, not tenant-owned. |
| `catalog.pos_status_mapping` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `integration_id UUID NOT NULL`; `provider_status TEXT NOT NULL`; `normalized_status TEXT NOT NULL`; `is_default BOOLEAN NOT NULL`; `valid_from TIMESTAMPTZ NOT NULL`; `valid_to TIMESTAMPTZ NULL`; composite tenant/site FK to integration. Establishment-owned; RLS by tenant/site. Provider-to-normalized status mapping is in proposed TD24; exact normalized vocabulary unresolved under P21. |
| `catalog.pos_sync_record` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `integration_id UUID NOT NULL`; `started_at TIMESTAMPTZ`; `finished_at TIMESTAMPTZ NULL`; `cursor_ref TEXT NULL`; `source_watermark TIMESTAMPTZ NULL`; `status TEXT`; `error_code TEXT NULL`; composite tenant/site FK to integration. Establishment-owned; RLS by tenant/site. Freshness representation and sync policy P22/P23 PROPOSED. |
| `catalog.business_category` | `id UUID PK`; `code TEXT NOT NULL`; `tenant_id UUID NULL`; `name TEXT NOT NULL`; `active BOOLEAN NOT NULL`; `created_at TIMESTAMPTZ NOT NULL`; `retired_at TIMESTAMPTZ NULL`; full keys `UNIQUE(id)` (the PK) and `UNIQUE(tenant_id,id)`; partial indexes `(code) WHERE tenant_id IS NULL` and `(tenant_id,code) WHERE tenant_id IS NOT NULL` are business uniqueness only, never FK targets. NULL means platform-owned baseline category. Child references use separate nullable `platform_category_id` and `tenant_category_id` FKs with a CHECK that exactly one is set when a category is required; optional category references allow both unset or exactly one set. Tenant-owned children keep a separate tenant-only FK when the composite `(tenant_id,tenant_category_id)` FK has a nullable column. Seven baseline codes are approved R2.1; extra category scope is P15 PROPOSED. |
| `catalog.product` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `internal_code TEXT NOT NULL`; `name TEXT NOT NULL`; nullable `platform_category_id UUID NULL` and `tenant_category_id UUID NULL`, CHECK both unset or exactly one set; `active BOOLEAN NOT NULL`; `created_at TIMESTAMPTZ NOT NULL`; `retired_at TIMESTAMPTZ NULL`; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; business unique `(tenant_id,establishment_id,internal_code)`. Platform category FK targets the full platform parent key; tenant category FK is composite `(tenant_id,tenant_category_id)` to the full tenant parent key. Keep a separate tenant-only FK to `org.tenant` because `tenant_category_id` is nullable. Menu is site scoped; unresolved category remains unclassified (R2/R28/R31); mapping scope remains unresolved with P15/F01. |
| `catalog.product_pos_mapping` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `integration_id UUID NOT NULL`; `product_id UUID NOT NULL`; `provider_product_id TEXT NOT NULL`; `valid_from TIMESTAMPTZ NOT NULL`; `valid_to TIMESTAMPTZ NULL`; tenant/site composite FKs to integration and product; partial unique `(tenant_id,integration_id,provider_product_id) WHERE valid_to IS NULL`. Preserve mapping history. |
| `catalog.cv_class_mapping` | `id UUID PK`; `tenant_id UUID NOT NULL FK`; `establishment_id UUID NULL`; optional `platform_model_version_id UUID NULL` / `tenant_model_version_id UUID NULL`, CHECK both unset or exactly one set; required `platform_category_id UUID NULL` / `tenant_category_id UUID NULL`, CHECK exactly one set; `cv_class TEXT NOT NULL`; `valid_from TIMESTAMPTZ NOT NULL`; `valid_to TIMESTAMPTZ NULL`; `created_by UUID NULL FK`; `created_at TIMESTAMPTZ NOT NULL`; `UNIQUE(tenant_id,id)` and, when establishment-scoped references require it, `UNIQUE(tenant_id,establishment_id,id)`. Scope-specific FKs target full parent keys. Keep a separate tenant-only FK wherever a nullable composite model/category FK is used. Tenant RLS applies; when establishment scope is present, establishment RLS and tenant-consistent composite FK apply. Whether tenant-wide and establishment-specific mappings coexist or inherit remains UNRESOLVED F01/P14; Cloud assigns category before matching (R2.2). No inheritance/precedence is specified. |
| `catalog.product_price_version` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `product_id UUID NOT NULL`; `price NUMERIC(p,s) NOT NULL`; `currency CHAR(3) NOT NULL`; `price_basis TEXT NOT NULL`; `valid_from TIMESTAMPTZ NOT NULL`; `valid_to TIMESTAMPTZ NULL`; `created_at TIMESTAMPTZ NOT NULL`; composite tenant/site FK to product. Establishment-owned; RLS by tenant/site. Immutable history; exact precision/basis encoding proposed. Historical amounts remain stable (R19/R31). |
| `catalog.menu_composition` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `parent_product_id UUID NOT NULL`; `component_product_id UUID NULL`; nullable `platform_component_category_id UUID NULL` / `tenant_component_category_id UUID NULL`; CHECK exactly one component branch is set (product, platform category, or tenant category); `quantity NUMERIC(12,3) NOT NULL CHECK(quantity > 0)`; `valid_from TIMESTAMPTZ`; `valid_to TIMESTAMPTZ NULL`; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; composite tenant/site FKs to parent and optional component product; scope-specific category FKs target full parent keys. Keep separate tenant-only FK to `org.tenant` for nullable tenant-category reference. Establishment-owned; RLS by tenant/site. Exact composition types/quantity precision PROPOSED; category quantity expansion before comparison APPROVED R3. |
| `source.pos_ticket` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `integration_id UUID NOT NULL`; `provider_ticket_id TEXT NOT NULL`; `source_created_at TIMESTAMPTZ NOT NULL`; `source_updated_at TIMESTAMPTZ NULL`; `received_at TIMESTAMPTZ NOT NULL`; `currency CHAR(3) NULL`; `provider_revision TEXT NULL`; composite tenant/site FK to integration; partial unique indexes `(tenant_id,integration_id,provider_ticket_id) WHERE provider_revision IS NULL` and `(tenant_id,integration_id,provider_ticket_id,provider_revision) WHERE provider_revision IS NOT NULL`. NULL revision means no revision supplied, not a shared revision. Source event/receipt times distinct APPROVED R34/TD21; normalized schema P21 PROPOSED. |
| `source.pos_raw_payload` | Candidate restricted ingestion record: `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `integration_id UUID NOT NULL`; `provider_delivery_id TEXT NULL`; `payload_hash TEXT NOT NULL`; `payload_ref TEXT NOT NULL`; `received_at TIMESTAMPTZ NOT NULL`; `processing_state TEXT NOT NULL`; `error_code TEXT NULL`; composite tenant/site FK to integration. Establishment-owned; RLS checks tenant and authorized establishment. Raw payload retention is unresolved; P26's 30-day value is PROPOSED. Avoid storing secrets in payload logs; object access is tenant-scoped. |
| `source.pos_ticket_event` | Candidate append-only change journal: `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `integration_id UUID NOT NULL`; `ticket_id UUID NOT NULL`; `provider_event_id TEXT NULL`; `provider_revision TEXT NULL`; `event_kind TEXT NOT NULL`; `source_occurred_at TIMESTAMPTZ NOT NULL`; `received_at TIMESTAMPTZ NOT NULL`; `payload_ref TEXT NULL`; composite tenant/site FKs to integration and ticket; partial unique `(tenant_id,integration_id,provider_event_id) WHERE provider_event_id IS NOT NULL`. Append-only POS history is directionally approved by R34; detailed event model TD25/P20–P25 is proposed. |
| `source.pos_ticket_line` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `ticket_id UUID NOT NULL`; `provider_line_id TEXT NULL`; `provider_revision TEXT NULL`; `product_id UUID NULL`; nullable `platform_category_id UUID NULL` / `tenant_category_id UUID NULL`; CHECK both category references unset or exactly one set; `quantity NUMERIC(12,3)`; `unit_price NUMERIC(p,s)`; `currency CHAR(3)`; `line_status TEXT`; `source_created_at TIMESTAMPTZ`; `source_updated_at TIMESTAMPTZ NULL`; `received_at TIMESTAMPTZ`; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; composite FK `(tenant_id,establishment_id,ticket_id)` to `pos_ticket(tenant_id,establishment_id,id)` and scope-specific optional product/category FKs to full parent keys; candidate partial unique provider-line indexes remain business uniqueness only, never FK targets. NULL line ID means no stable provider line identity; NULL revision means no revision supplied. Keep separate tenant-only FK when composite category FK includes a nullable column. Provider update/revision semantics and whether candidate business indexes are valid remain UNRESOLVED under P21. Sales-line data APPROVED R5; lifecycle mapping and precision PROPOSED. |
| `source.pos_payment` | Candidate payment entity: `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `ticket_id UUID NOT NULL`; `provider_payment_id TEXT NULL`; `amount NUMERIC(p,s) NOT NULL`; `currency CHAR(3) NOT NULL`; `status TEXT NOT NULL`; `source_occurred_at TIMESTAMPTZ NOT NULL`; `received_at TIMESTAMPTZ NOT NULL`; composite tenant/site FK to ticket. Establishment-owned; RLS by tenant/site. Payment state is retained only where provider exposes it; unpaid active lines still count as declared (R5). Payment-to-line allocation is not inferred. |
| `source.pos_adjustment` | Candidate separate void/refund record: `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `ticket_line_id UUID NOT NULL`; `kind TEXT CHECK(kind IN ('VOID','REFUND'))`; `quantity NUMERIC(12,3) NULL`; `amount NUMERIC(p,s) NULL`; `currency CHAR(3)`; `source_occurred_at TIMESTAMPTZ`; `received_at TIMESTAMPTZ`; `provider_adjustment_id TEXT NULL`; composite FK `(tenant_id,establishment_id,ticket_line_id)` to `pos_ticket_line(tenant_id,establishment_id,id)`; partial unique `(tenant_id,ticket_line_id,provider_adjustment_id) WHERE provider_adjustment_id IS NOT NULL`. NULL adjustment ID means provider supplies no stable identifier. Establishment-owned; RLS checks tenant and authorized establishment. Distinct void/refund treatment APPROVED R12; partial allocation/precedence UNRESOLVED F08. |
| `source.cv_observation` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `box_id UUID NOT NULL`; `camera_id UUID NOT NULL`; `schema_version TEXT NOT NULL`; `event_id UUID NOT NULL`; `event_type TEXT NOT NULL CHECK(event_type='HANDOVER_DETECTED')`; `cv_class TEXT NOT NULL`; `confidence DOUBLE PRECISION NOT NULL CHECK(confidence BETWEEN 0 AND 1)`; `quantity INTEGER NOT NULL CHECK(quantity >= 1)`; `detected_at TIMESTAMPTZ NOT NULL`; `model_version TEXT NOT NULL`; `evidence TEXT NULL`; `received_at TIMESTAMPTZ NOT NULL` (server metadata, not a TD17 event field); composite tenant/site FKs to box and camera; unique `(tenant_id,box_id,event_id)`. No commercial category, `configuration_version`, or extra provenance field. Establishment-owned, RLS by tenant/site. TD17 event fields are preserved (R2.2/R14/R34/R36). |
| `source.evidence_reference` | Candidate `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `source_type TEXT NOT NULL`; `source_id UUID NOT NULL`; `object_ref TEXT NOT NULL`; `captured_at TIMESTAMPTZ NULL`; `received_at TIMESTAMPTZ NOT NULL`; `access_policy JSONB NOT NULL`; tenant/site-consistent FK to source object where representable. Establishment-owned, RLS by tenant/site; snapshot access is restricted/audited; snapshot availability and retention unresolved (R33/P11/F11). |

### 4.5 Reconciliation and platform operations

| Entity | Proposed attributes (type; nullability; key/constraint; scope; lifecycle; status/source) |
|---|---|
| `recon.run` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `tenant_config_version_id UUID NULL`; `establishment_config_version_id UUID NULL`; CHECK exactly one config reference is set; `service_date DATE`; `started_at TIMESTAMPTZ`; `completed_at TIMESTAMPTZ NULL`; `reason TEXT`; `input_watermark JSONB NULL`; `result TEXT`; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; full tenant/site FK to establishment; config FKs target full tenant or tenant/site parent keys respectively. Keep direct tenant-only FK because config-reference columns are nullable. Establishment-owned; RLS by tenant/site. Run inputs/algorithm/finalization are **PROPOSED**; window/watermark and replay unresolved F03/F05. |
| `recon.case` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `tenant_config_version_id UUID NULL`; `establishment_config_version_id UUID NULL`; CHECK exactly one config reference is set; `service_date DATE`; `reconciliation_status TEXT`; `anomaly_type TEXT NULL`; `created_at TIMESTAMPTZ`; `updated_at TIMESTAMPTZ`; `closed_at TIMESTAMPTZ NULL`; `amount NUMERIC(p,s) NULL`; `currency CHAR(3) NULL`; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; full tenant/site FK to establishment; config FKs target full tenant or tenant/site parent keys respectively. Keep direct tenant-only FK because config-reference columns are nullable. Establishment-owned; RLS by tenant/site. Status dimensions must stay distinct per R4; exact lifecycle unresolved F15. |
| `recon.candidate_match` / `recon.allocation` | Candidate links from case to POS line/CV event: `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `run_id UUID NOT NULL`; nullable source IDs for candidate rows, required source IDs only if/when an allocation row is defined; category, quantity `NUMERIC(12,3)`, decision/reason. Composite tenant/site FKs to run, case, POS line and CV observation. Establishment-owned; RLS checks tenant and authorized establishment. Uniqueness preventing source-unit reuse is required by R8, but allocation granularity, partial quantity, tie-break and locking remain unresolved F04/F08; do not finalize schema constraints yet. Candidate names are not a decision to split or combine the entities. |
| `recon.case_evidence` | `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `case_id UUID NOT NULL`; `evidence_reference_id UUID NOT NULL`; `relationship TEXT`; composite key and tenant/site composite FKs to case and evidence reference. Establishment-owned; RLS checks tenant and authorized establishment. Evidence provenance must be traceable R33; retention/access unresolved. |
| `recon.review_record` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `case_id UUID NOT NULL`; `actor_user_id UUID FK`; `action TEXT`; `comment TEXT NULL`; `occurred_at TIMESTAMPTZ`; `previous_value JSONB NULL`; `new_value JSONB NULL`; composite tenant/site FK to case. Establishment-owned; RLS checks tenant and authorized establishment. Manager may confirm/contest/comment/mark reviewed per R33.3; exact review-state semantics P17 PROPOSED. |
| `ops.audit_event` | `id UUID PK`; `tenant_id UUID NULL`; `establishment_id UUID NULL`; `actor_type TEXT`; `actor_id UUID NULL`; `action TEXT`; `target_type TEXT`; `target_id TEXT`; `occurred_at TIMESTAMPTZ`; `correlation_id UUID`; `change_ref JSONB NULL`. Append-only expectation, secrets excluded, access audited (R25/R33/R35). Retention/delete policy unresolved. |
| `ops.notification` | `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `source_case_id UUID NOT NULL`; `recipient_user_id UUID NOT NULL`; `kind TEXT NOT NULL`; `created_at TIMESTAMPTZ NOT NULL`; `delivery_state TEXT NOT NULL`; `delivered_at TIMESTAMPTZ NULL`; candidate unique `(tenant_id,establishment_id,source_case_id,recipient_user_id,kind)`. Dashboard alert at-most-once requirement R32; channel/delivery guarantees are not approved. |
| `ops.notification_delivery` | Candidate delivery history: `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `notification_id UUID NOT NULL`; `channel TEXT NOT NULL`; `status TEXT NOT NULL`; `created_at TIMESTAMPTZ NOT NULL`; tenant/site composite FK to notification. Establishment-owned, RLS by tenant/site. Channel and retry semantics remain unresolved. |
| `ops.sync_delivery` | Candidate per-event receipt history: `id UUID PK`; `tenant_id UUID NOT NULL`; `establishment_id UUID NOT NULL`; `box_id UUID NOT NULL`; `event_id UUID NOT NULL`; `batch_id UUID NULL` (**PROPOSED**, envelope detail); `received_at TIMESTAMPTZ NOT NULL`; `disposition TEXT NOT NULL CHECK(disposition IN ('accepted','duplicate','rejected'))`; tenant/site composite FK to box. Establishment-owned, RLS by tenant/site. Idempotency key scope and rejection reason detail remain open under TD17/R34. |
| `ops.outbox_message` | Candidate `id UUID PK`; `tenant_id UUID NULL`; `establishment_id UUID NULL`; `aggregate_type TEXT`; `aggregate_id UUID`; `event_type TEXT`; `payload JSONB`; `created_at TIMESTAMPTZ`; `published_at TIMESTAMPTZ NULL`; `attempt_count INTEGER`. Site-bound work has both scope IDs and tenant-consistent FK; tenant-bound work has tenant only; platform work has neither. Scoped rows use matching RLS; platform rows are restricted/audited. Durable signaling is a proposed pattern; worker and scheduling infrastructure are not selected here. |
| `ops.background_job` | Candidate only if needed: `id UUID PK`; `tenant_id UUID NULL`; `establishment_id UUID NULL`; `kind TEXT`; `scope JSONB`; `state TEXT`; `created_at TIMESTAMPTZ`; `started_at TIMESTAMPTZ NULL`; `finished_at TIMESTAMPTZ NULL`; `error_code TEXT NULL`; CHECK `establishment_id IS NULL OR tenant_id IS NOT NULL`; composite tenant/site FK when scoped. Scope is platform, tenant, or establishment according to non-null scope IDs; scoped rows use RLS, platform rows are restricted/audited. This is not a mandate for a job framework/table; execution infrastructure remains a decision. |
| `ops.operational_error` | `id UUID PK`; `tenant_id UUID NULL`; `establishment_id UUID NULL`; `box_id UUID NULL`; `component TEXT NOT NULL`; `code TEXT NOT NULL`; `occurred_at TIMESTAMPTZ NOT NULL`; `correlation_id UUID NOT NULL`; safe metadata JSONB; CHECK `establishment_id IS NULL OR tenant_id IS NOT NULL`; CHECK `box_id IS NULL OR (tenant_id IS NOT NULL AND establishment_id IS NOT NULL)`; composite scope FKs to establishment and box when present. Both scope IDs NULL means platform-wide; tenant only means tenant-wide; site/box scope uses tenant/site RLS. NULL never means unknown ownership. Exclude secrets/provider raw credentials; retention and operational thresholds unresolved. |

#### Scope audit and tenant-consistency requirements (PROPOSED)

The following classification applies to every candidate entity above. It explicitly completes scope columns omitted from compact dictionary rows; physical schemas must declare every listed column. Every tenant-scoped entity has the full parent key `UNIQUE(tenant_id,id)`; every establishment-scoped entity has that key plus `UNIQUE(tenant_id,establishment_id,id)` wherever establishment-scoped children reference it. These full keys are declared constraints, not partial indexes. Tenant-owned child rows use composite FKs `(tenant_id,parent_id)`; establishment-owned children use `(tenant_id,establishment_id,parent_id)` where the parent is site-owned. Where a composite FK includes a nullable column, declare a separate tenant-only FK as well. For platform/tenant variant parents, child references use two nullable scope-specific FK columns with a CHECK requiring exactly one set for required references; an optional reference may have neither set or exactly one set. RLS predicates apply to each tenant/establishment row, including child and history tables.

| Scope | Entities | RLS / exception rationale |
|---|---|---|
| Platform | `identity.user`, `identity.password_credential`, `identity.authenticator`, `identity.session`, `identity.role`, `identity.permission`, `identity.role_permission`, `catalog.pos_provider`; platform variant of `device.model_version`; platform baseline variant of `catalog.business_category` | Shared identity/reference rows; user rows are platform identities, with tenant access mediated through membership. Restricted platform access, no tenant RLS. Nullable model/category tenant IDs explicitly mean platform-wide; platform access is restricted. |
| Tenant | `org.tenant`, `org.membership`, `org.support_access_grant`, tenant-scoped `device.configuration_version`, tenant variant of `device.model_version`, tenant extension `catalog.business_category` | `org.tenant.tenant_id` is the tenant root key; its RLS predicate checks that key against trusted authorized tenant context. Other rows require `tenant_id NOT NULL`, tenant-consistent composite FKs and tenant RLS. |
| Establishment | `org.establishment`, `org.membership_establishment`, `device.edge_box`, `device.credential`, `device.camera`, `device.detection_zone`, establishment-scoped `device.configuration_version`, `device.configuration_assignment`, `device.configuration_sync`, `device.health_observation`, `device.model_assignment`, `device.command`, `catalog.pos_integration`, `catalog.pos_status_mapping`, `catalog.pos_sync_record`, `catalog.product`, `catalog.product_pos_mapping`, `catalog.product_price_version`, `catalog.menu_composition`, `source.pos_ticket`, `source.pos_raw_payload`, `source.pos_ticket_event`, `source.pos_ticket_line`, `source.pos_payment`, `source.pos_adjustment`, `source.cv_observation`, `source.evidence_reference`, `recon.run`, `recon.case`, `recon.candidate_match`, `recon.allocation`, `recon.case_evidence`, `recon.review_record`, `ops.notification`, `ops.notification_delivery`, `ops.sync_delivery` | Require both `tenant_id NOT NULL` and `establishment_id NOT NULL`, composite organization and parent FKs, tenant plus establishment RLS. Candidate/review/allocation semantics remain as qualified in F03–F08/F15. |
| Scope varies by operation | `catalog.cv_class_mapping`, `ops.audit_event`, `ops.outbox_message`, `ops.background_job`, `ops.operational_error` | `catalog.cv_class_mapping` must carry `tenant_id NOT NULL` and may carry `establishment_id`; whether tenant-wide and establishment-specific mappings coexist or inherit is UNRESOLVED (F01/P14), so no inheritance or precedence is implied. Audit/work/error rows carry tenant and optionally establishment when tied to tenant/site activity; both absent means explicitly platform-wide. `ops.audit_event`, `ops.outbox_message`, and `ops.background_job` declare nullable `tenant_id` and `establishment_id` with `CHECK(establishment_id IS NULL OR tenant_id IS NOT NULL)`; tenant/site-scoped rows use composite organization FKs and corresponding tenant/site RLS. For `ops.operational_error`, nullable `box_id` additionally requires tenant and establishment and a composite FK to `device.edge_box`. Scoped rows use tenant/site RLS; platform rows require a restricted, audited platform path. |

For rows with optional platform scope, NULL has the explicit platform-wide meaning above; it never means unknown ownership. Partial unique indexes in the following table are only business-uniqueness constraints and are never FK targets. Device and CV identity consistently uses `box_id`, which references `device.edge_box.id`; no alternate device identifier column appears in the proposed data model or TD17 event. `box_id`, `camera_id`, and all parent IDs are declared columns/FKs; do not use an undeclared generic `scope` field. The configuration `scope` discriminator is explicitly declared in `device.configuration_version` in §4.3.

#### Nullable unique constraints (PROPOSED)

| Constraint | NULL meaning and implementation |
|---|---|
| `source.pos_ticket.provider_revision` | NULL means no revision provided: separate partial unique indexes for NULL and NOT NULL revisions as described above. |
| `source.pos_ticket_line.provider_line_id` / `provider_revision`, `source.pos_ticket.provider_revision`, `source.pos_adjustment.provider_adjustment_id`, `source.pos_ticket_event.provider_event_id`, `catalog.product_pos_mapping.valid_to` | Missing external identifier is not an identity: candidate partial unique indexes distinguish NULL/not supplied from present values. POS line/ticket revision identity remains unresolved under P21; the indexes are proposed, not approved. Active-row uniqueness on `valid_to IS NULL` uses a partial index. `catalog.product.internal_code` is explicitly NOT NULL for its scoped unique key. |
| `device.model_version.tenant_id`, `catalog.business_category.tenant_id` | NULL is platform-wide: separate partial indexes may enforce business uniqueness by platform/tenant scope; their full unique parent keys are separate constraints and never partial. |
| `device.configuration_version.establishment_id` | NULL means tenant-wide configuration (when `scope='TENANT'`), while non-NULL identifies establishment config. Partial unique indexes by declared scope may enforce version business uniqueness; full tenant and tenant/site parent keys are separate constraints and never partial. |
| `source.pos_ticket.currency` and other nullable non-key attributes | NULL does not participate in uniqueness; no unique constraint is defined for them. |

### 4.6 ER diagrams

The logical ERD is split by domain in [the UML directory](uml/). Dashed and labelled candidate objects represent unresolved/proposed structures. Diagram keys use logical identifiers and do not imply finalized SQLAlchemy tables. See `erd-overview.puml`, `erd-identity-organization.puml`, `erd-device-configuration.puml`, `erd-pos-menu.puml`, `erd-observation-reconciliation.puml`, and `erd-operations.puml`.

### 4.7 Platform control and release entities — PROPOSED

These are additive logical entities and do not alter any approved table. Reuse `ops.audit_event` for administrative changes; do not create a separate control-plane audit table. Every row below is **PROPOSED** and has an explicit scope classification.

| Entity | Scope | Status and proposed integrity rules |
|---|---|---|
| `control.feature_flag` | Platform | **PROPOSED.** Platform-owned definition, no `tenant_id`. Activation values are represented by scoped entitlements. Any referenced parent key must have a full `UNIQUE` constraint, never a partial unique index. |
| `control.entitlement` | Tenant or establishment | **PROPOSED.** `tenant_id UUID NOT NULL`; `establishment_id UUID NULL` means tenant scope; `UNIQUE(tenant_id,id)` and `UNIQUE(tenant_id,establishment_id,id)`; direct tenant-only FK to `org.tenant(tenant_id)` plus, for establishment rows, composite FK `(tenant_id,establishment_id)` to `org.establishment(tenant_id,id)`, whose full unique key is `(tenant_id,id)`. Keep the direct tenant FK because `establishment_id` is nullable in the composite FK. Use separate partial unique indexes `(tenant_id,feature_flag_id) WHERE establishment_id IS NULL` and `(tenant_id,establishment_id,feature_flag_id) WHERE establishment_id IS NOT NULL` for business uniqueness only; do not rely on NULL uniqueness or use these indexes as FK targets. |
| `release.release` | Platform | **PROPOSED.** Registry entry for one Cloud, Web, or Edge release; no tenant scope. |
| `release.release_artifact` | Platform | **PROPOSED.** Artifact metadata (version, checksum, signature reference) references a release through its full unique parent key; no tenant scope. Artifact bytes remain in controlled artifact storage. The signature reference does not select a signing scheme. |
| `release.rollout` | Platform | **PROPOSED.** Rollout control row with targets, stages, status, and pause state. Target scope must be explicit; tenant or establishment target references use full parent unique keys and tenant-consistent constraints. |
| `release.compatibility_entry` | Platform | **PROPOSED.** Compatibility record for supported contract and runtime versions; no tenant scope. |

Tenant-owned rows must carry `tenant_id NOT NULL`, use tenant-inclusive composite keys/FKs, and be tenant-scoped in access policy. Nullable scope and uniqueness follow §4.1. No referenced parent key may be a partial unique index. If a composite FK contains a nullable column, also declare a separate tenant-only FK so tenant membership remains enforced when the composite reference is NULL.

## 5. Tenant isolation, security, and lifecycle

### 5.1 Application and database controls

Authorization is performed server-side for every request and action; tenant/site scope comes from authenticated principal and authorized relationships, never solely from request body/path. Application repositories must require explicit authorized scope. Every tenant/establishment-owned row has a direct tenant-only FK to `org.tenant`, in addition to full unique parent keys and tenant-consistent composite FKs. Keep that tenant FK when a nullable child reference participates in a composite FK. Partial unique indexes enforce business uniqueness only and are never FK targets. For platform/tenant variant parents, child references use distinct nullable platform and tenant FK columns with the §4.1 CHECK rule. Object storage paths/access checks must also be tenant-scoped (R22). These proposed schema conventions do not replace server-side authorization.

PostgreSQL Row-Level Security (RLS) is **PROPOSED defense in depth**, not a guarantee of complete tenant security. Recommended policy shape: enable and force RLS on tenant/establishment-owned tables; `USING` and `WITH CHECK` compare `tenant_id` with transaction-local tenant context set only by trusted Cloud middleware after authorization. For rows with `establishment_id`, also require that site to be in a trusted authorized-establishment context; tenant-wide rows with no site use tenant scope only. A nullable platform row is accessible only through a separately authorized, audited platform path. Use a restricted runtime DB role that does not own tables, has no `BYPASSRLS`, and cannot change schema. Clear/reset context safely on pooled connection checkout/check-in; set context transaction-locally to avoid tenant leakage. SuperAdmin cross-tenant operations use separately audited authorization and narrowly scoped privileged paths, never a caller-set arbitrary tenant context. Migration/maintenance roles are separate and unavailable to request handlers.

RLS tests must include absent context, wrong tenant select/insert/update/delete, pooled connection reuse, `WITH CHECK`, joins/views, background jobs, support access, and privileged migration/service roles. Test application policy independently from database policy; test storage authorization too. This combined strategy is **PROPOSED** pending DBA/security review. RLS does not validate business authorization, correct context provenance, non-database storage access, or safe privileged code by itself.

### 5.2 Transactions, idempotency, immutability

POS and CV source records preserve external IDs, source/event time, receipt time, provenance, and deduplication outcome. Cloud acknowledges only after durable acceptance. Duplicate deliveries return the existing outcome and never create duplicate sales, detections, or alerts (R34). Audit records are append-only by application policy and database permissions; corrections are new history records. Versioned configuration is immutable; an update creates a new version. Financial amounts use decimal arithmetic; historical alert amounts do not change from later menu edits (R19.2).

Edge commits an event to SQLite before considering it durable/publishable. It retries stable IDs and removes/marks only explicitly acknowledged IDs. Failure, restart, or network loss must not silently discard unacknowledged events (R37). Queue capacity, full-disk behavior, event/snapshot retention, and poison-event handling need decisions.

### 5.3 Data lifecycle, backup, and recovery

Do not invent retention periods or deletion guarantees. R26 says nonpayment does not delete data; R39 specifies backup direction and targets (daily backup, 14–30 day retention, monthly restoration test, RPO ≤24 hours, RTO <4 hours). Those are approved baseline targets, but actual operational performance is not evidenced here. R37 specifies an Edge event queue of 72 hours or disk limit, snapshot eviction before events, and an 80% disk alert. These are Edge queue requirements, not Cloud source-data retention periods. Snapshot/raw POS/CV retention, tenant closure, export, deletion, legal holds, privacy review, and CNDP status are unresolved (F11). Backups must be access-controlled and restoration tested; backup expiration follows an approved schedule.

## 6. Cloud modular-monolith interfaces

### 6.1 Interface conventions

Domain/application code uses explicit types and framework-neutral service operations. FastAPI/Pydantic form the transport adapter; SQLAlchemy repositories and POS/object-store/channel clients are infrastructure adapters. Use Python `Protocol` only for meaningful seams. Validate external DTOs at boundaries. Domain errors map to stable safe API errors and correlation IDs; no SQL, stack trace, credential, or provider secret is exposed. Decimal is used for financial arithmetic. Module transactions are owned by application use cases.

All signatures and examples below are **PROPOSED** unless the source explicitly states a narrower approved behavior. Common conceptual service result: `Result[T, DomainError]`; common error codes include `VALIDATION_FAILED`, `UNAUTHENTICATED`, `FORBIDDEN`, `NOT_FOUND`, `CONFLICT`, `IDEMPOTENCY_CONFLICT`, `SOURCE_NOT_READY`, and `TEMPORARY_UNAVAILABLE`. These codes are not approved wire constants.

### 6.2 Modules and operation boundaries

| Module / owner | Public operations (conceptual input → output) | Dependencies, validation, authorization, transaction/events, failures | Test boundary |
|---|---|---|---|
| Identity & authentication | `authenticate(Credential) → Principal`; `start_session`; `revoke_session`; `authorize(Principal, Action, Scope)` | Verify own credential/MFA policy; enforce role and site grant; credential/session storage adapter. Safe auth errors. Session type/MFA mechanism unresolved. Auth/audit transaction as appropriate. | Password/MFA adapter tests; role and negative auth tests; session expiry/revocation. |
| Tenancy & organization | `create_tenant`; `create_establishment`; `invite_manager`; `assign_membership` | SuperAdmin authorization; tenant ownership from context; unique identities; transaction with audit; distinguish tenant account status from site operational readiness. | Tenant isolation, onboarding readiness and duplicate idempotency integration tests. |
| Establishment management | `get/list/update`; `readiness_check` | Manager reads only assigned sites; SuperAdmin cross-tenant operations audited. Service timezone and operational configuration validated. | Scope denial, status model, checklist fixtures. |
| POS integration | `configure`; `test_connection`; `ingest(provider payload)`; `sync(cursor)` | Connector adapter normalizes source lines; credentials via secret store; no provider SDK in domain. Never infer absence of sale from outage; preserve provider/source IDs and lifecycle. P20–P26 details remain proposed. | Fixture contract per connector; provider outage, malformed response, duplicate, update and capability tests. |
| Product/menu mapping | `upsert_product`; `map_pos_product`; `set_category`; `set_composition`; `import_menu` | Manager may manage authorized menu per R30; category/mapping administration rights per approved role boundaries; do not assign arbitrary category; preserve history; changes audited. Mapping scope/inheritance F01. | CSV/import validation, historical price/category, role and mapping boundary tests. |
| CV event ingestion | `ingest_batch(DevicePrincipal, EventBatch) → Receipt` | Authenticate active device; validate schema/identity against registered box/site/camera; dedupe stable event IDs; attach server receipt time; commit before ack. Rejected schema vs accepted-but-incomplete semantics follow R34. | Valid/invalid fixture, duplicate, tenant spoof, partial failure and durable-before-ack integration tests. |
| Reconciliation | `reconcile(Scope, ServiceDate, Inputs, ConfigVersion) → Run`; `get_case` | Cloud-only business rules; load POS/CV/config scope; apply mapping/category/composition, thresholds and approved gates; decimal estimate; persist case/allocation/audit consistently. Matching, partial quantities, correction/finalization and locks unresolved (F03–F08/F15). | Rule tests against approved R criteria; deterministic fixtures only after decisions; transaction/concurrency/invariant tests. |
| Device management | `register_box`; `revoke_box`; `attach_camera`; `record_health`; `record_command_result` | SuperAdmin operations; box belongs to one establishment; camera-box same site; runtime readiness gates from R36.3; secret masking and audit. Pairing details TD13 direction; exact credential mechanics unresolved. | Pair/revoke, cross-site rejection, credential rotation and secret redaction. |
| Configuration & model management | `publish_config`; `get_assigned_config`; `record_applied_version`; model registry/assignment operations | Cloud is canonical configuration owner; immutable versions; schema/model compatibility checked; Edge reports applied status. Model formats/assignment inheritance remain unresolved. | Version concurrency, tenant references, compatibility and rollback-history tests. |
| Audit | `append(AuditRecord)`; `query(Principal, AuditFilter)` | Append-only; actor/system provenance; never log secrets; support access itself logged; transactionally coupled changes where required. | Immutability, masking, scope and failure atomicity. |
| Notifications | `create_for_case`; `deliver_pending` | Generate only for R32 eligible anomaly types/thresholds; manager recipient within site; at-most-once logical notification; delivery adapter separate. Channels and guarantees unresolved. | Duplicate case, recipient scope, retry/outbox and threshold fixtures. |
| Reporting & analytics | `query(Principal, ReportQuery) → ReportPage` | Read-only scoped queries; report quantities/statuses/estimates; estimates labelled as estimates; query range and pagination limits need API decision. | Aggregation fixtures, tenant/site scopes, correction/history semantics. |
| Background worker capability | `process_pending_work`; module-specific async jobs | Capability is part of Cloud architecture. Candidate consumers: POS synchronization, reconciliation triggers, notification delivery, report generation. Job engine, schedule, queue, retries, and infrastructure are **UNRESOLVED/PROPOSED**; never make Redis sole durable record. | Idempotent worker execution, duplicate wakeups, crash/restart, transaction/outbox tests once mechanism selected. |
| Platform controls and releases (P28 PROPOSED) | `set_feature_entitlement(actor, flag, tenant_or_establishment, state)`; `configure_runtime(actor, scoped_config, expected_version)`; `register_release(actor, release_metadata)`; `plan_or_pause_rollout(actor, rollout_id, action)`; `rollback_release(actor, rollout_id, target_version)`; `check_compatibility(component, contract_version, runtime_version)` | Internal Control API; separate platform permissions from tenant roles. Tenant scope is derived and checked server-side. Existing-feature activation/configuration, entitlements, thresholds, permissions, and rollback are runtime control. The dashboard cannot author/upload executable code or execute code on Cloud/Edge. New code is built, tested, and deployed by CI, backward-compatible, shipped disabled, then activated per tenant in stages. UI changes use approved components and flags. Administrative changes reuse `ops.audit_event`. Operations and route details remain **PROPOSED**. | Authorization separation, audit, concurrency, compatibility, staged pause/rollback, and cross-tenant denial checks when implemented. |

### 6.3 Dependency direction

HTTP/API adapters call application use cases. Application coordinates domain policies, repositories, audit, and transaction boundary. Domain does not import FastAPI, SQLAlchemy, Redis, provider SDKs, or object-store SDKs. Adapters translate transport/provider errors to typed application errors. Frontend and Edge have no direct database access. POS connector does not own reconciliation. Notification delivery does not mutate case status. These are approved responsibility boundaries; exact package paths are proposed.

## 7. Edge runtime interfaces

Rust traits below describe candidate seams, not mandatory one-trait-per-type design. Use bounded channels; isolate blocking GStreamer/ONNX work from Tokio executor threads; keep tracker state exclusively per camera; share one model session only within the runtime binding's thread-safety constraints. Trait signatures and error type are **PROPOSED**.

| Component/trait | Candidate operations and types | Ownership, concurrency, lifecycle, failure | Test boundary |
|---|---|---|---|
| `CameraSource` | `async fn next_frame(&mut self, cancel) -> Result<Option<Frame>, ComponentError>`; `health`; `close` | Owns one local RTSP pipeline and credentials; one supervisor/task per camera; cancellation and reconnect lifecycle explicit; failures isolated between cameras. | Fake frame stream, cancellation/reconnect tests, site hardware integration. |
| `VideoPipeline` | `run(camera_id, Receiver<Frame>, Sender<Detection>, cancel)` | Per-camera bounded processing/preprocessing; owns task children, metadata and backpressure handling. Frame drop/sampling policy explicit but unresolved. | Synthetic frames, bounded-channel overload and shutdown. |
| `InferenceEngine` | `infer(&PreprocessedFrame) -> Result<Vec<RawDetection>, ComponentError>` | One shared ONNX session initially; centralized scheduling; one in-flight request target; no starvation guarantee absent approved policy/benchmark. Inference on blocking worker. | Fake inference; model compatibility; representative-device benchmarks. |
| `ObjectTracker` | `update(detections, EventTime) -> Result<Vec<TrackedObject>>`; `reset(reason)` | One tracker per camera, not shared; preserves camera/time provenance; no commercial categories or matching. | Deterministic tests for identity, discontinuity and camera isolation. |
| `EventPublisher` | `publish(CvObservation) -> Result<PublishOutcome>` | Constructs observation with stable ID and source/config/model references; requires local durable append before network wake; never declares financial/anomaly outcome. | Serialization fixtures, store failure behavior, duplicate IDs. |
| `LocalEventStore` | `append(&CvEvent)`; `pending(limit)`; `acknowledge(ids)`; migration/health operations | SQLite/SQLx adapter; append transaction is durability boundary; unacknowledged records survive restart; ack only explicit accepted/duplicate receipt. Disk full/corruption is surfaced. | Reopen/crash durability, idempotent ack, migration, disk/error injection. |
| `CloudSyncClient` | `register`; `fetch_config(version?)`; `upload(EventBatch)`; `report_health`; command poll/ack if approved | Reqwest HTTPS/JSON adapter; authenticates device; sends oldest persisted events with stable IDs; handles retryable vs permanent errors without deletion. Exact routes/auth are unresolved/proposed. | Mock HTTP, contract fixtures, auth expiry, partial receipt and timeout. |
| `DeviceHealthMonitor` | `snapshot() -> DeviceHealth`; `run(Sender<DeviceHealth>, cancel)` | Aggregates camera, runtime/model, disk, queue, resource and sync health; separate operational state from commercial case status. Cadence/thresholds unresolved (TD8, P18). | Fake clock/sources, per-camera failure and thresholds after approval. |

**Resource lifecycle:** supervisor starts one independent camera pipeline per assigned camera; bounded queues feed centralized shared inference. Shutdown cancels tasks, joins children, flushes committed local state, closes RTSP/model/SQLite handles, and reports errors. Do not silently drop persisted events. Scheduler fairness, stale-frame drop thresholds, reconnect intervals and queue capacity require explicit decisions/benchmarks. Two RTSP cameras are an initial target, not a production guarantee (ADR-EDGE-002).

## 8. Cloud–Edge contracts

### 8.1 Approved protocol and unresolved details

Approved: Edge-initiated REST over HTTPS/TLS with JSON, versioned contracts, authenticated device communication, unique event IDs and idempotent sync; Edge offline persistence; Cloud owns configuration and commercial processing (R34, R36–R38, TD12–TD18). TD12 includes the versioned `/api/edge/v1` namespace and operations for register, config, events, heartbeat, sync, commands/acknowledgements and authorized snapshots. Exact payloads, authentication mechanism/header, per-operation path/method, limits, retry intervals, and error mapping are not promoted unless explicitly approved; detailed P14–P19/P27-dependent choices remain proposed.

TD12 establishes the versioned `/api/edge/v1` namespace and route operations as the approved interface direction: `POST /register`, `GET /config`, `POST /events`, `POST /heartbeat`, `POST /sync`, `GET /commands`, `POST /commands/{id}/result`, `GET /models/{version}`, `GET /runtime/{version}`, and `POST /snapshots`. R36.2 describes the same communication without enumerating paths. Alternate `/api/v1/devices/...` paths in `interface-contracts.md` are proposal-only and do not replace TD12. Detailed payloads, credentials, limits, errors, and retry mechanics remain proposed/unresolved where linked to P14–P19/P27.

### 8.2 Operation catalogue

| Operation | Method/path | Request/response shape | Auth, errors, idempotency, owner/status |
|---|---|---|---|
| Pair/register | TD12 `POST /api/edge/v1/register` direction; exact body/path version details pending | Request contains one-time pairing code and runtime identity; response contains device identity and provisioned credential material. | Device registration owned by Cloud. TD13 pairing flow is approved direction; secret format, expiry/rotation details are proposed. Reject expired/revoked/mismatched code. One-time code redemption must be replay-safe. |
| Fetch configuration | TD12 `GET /api/edge/v1/config` direction | Response contains assigned configuration/model references and schema version; no-change representation unresolved. Applied version is reported separately. | Authenticated device scope; Cloud canonical. Immutable config versions recommended. Exact ETag/cursor/error behavior proposed. |
| Upload CV events | TD12 `POST /api/edge/v1/events` direction | Example below. Receipt identifies accepted, duplicate, and rejected event IDs; exact partial-batch atomicity/schema unresolved. | Authenticated active box; stable per-event ID, retry same IDs; durable Cloud commit before acceptance. No matching in Edge. Batch limits in P27/TD30 are proposed, not approved. |
| Queue synchronization | TD12 `POST /api/edge/v1/sync` direction | Device reports queue state/cursor and receives sync outcome or continuation instructions; exact semantics unresolved. | Edge initiates; Cloud ingestion owner. Idempotency and offline replay required; retention/capacity and cursor policy unresolved. |
| Health heartbeat | TD12 heartbeat direction; TD12 list names heartbeat (TD30 separately calls `/heartbeat`) | Device/runtime/camera/resource/sync observation with source and receipt time. | Device-authenticated; telemetry does not become anomaly evidence by itself. Cadence/offline threshold unresolved; 60-second/3-missed value is P18. |
| Commands and acknowledgement | TD12 commands/acknowledgements direction | Cloud command identity/type/parameters/expiry; Edge result and applied state. Command allowlist and transport unresolved. | Cloud authorizes command; Box initiates polling/channel. Duplicate command/ack must be idempotent. Proposed lifecycle is in `state-command.puml`; no destructive semantics inferred. |
| Authorized snapshot upload | TD12 snapshot direction | Content metadata, case/device/camera identity, capture time, object reference/bytes policy. | Explicit authorization and restricted access/audit (R25/R33/R36). Size, retention, transport, encryption and supported cases unresolved. |

### 8.3 TD17 CV event contract

TD17 governs the event fields. The event JSON Schema and fixture files under `packages/contracts/schemas/` and `packages/contracts/fixtures/` are **PROPOSED validation artifacts** for the approved field contract. The version identifier value, batch/envelope layout, `batch_id`, and `configuration_version` remain **PROPOSED** and are not included as event fields. Category is absent; the Cloud maps `cv_class` (R2.2). The event contains `schema_version`, `event_id`, `event_type` (`HANDOVER_DETECTED`), `tenant_id`, `establishment_id`, `box_id`, `camera_id`, `cv_class`, numeric `confidence` from 0 through 1, integer `quantity` >= 1, UTC ISO 8601 `detected_at`, `model_version`, and optional `evidence`.

R34 permits rejection for ingestion validation failure and accepted events with missing/invalid required classification or matching attributes to become `DATA_INCOMPLETE`. TD17/R4 do not enumerate which missing attributes fall into each path; that decision remains **UNRESOLVED**. The schema validates the listed TD17 shape, but does not define a business outcome for incomplete downstream attributes. Per-event receipt outcomes are `accepted`, `duplicate`, or `rejected`; a rejection reason is returned for rejected events. Receipt envelope details remain **PROPOSED**.

```json
{
  "schema_version": "rada.cv.events/v1",
  "event_id": "6e8e2f9b-7a3e-4ae1-8f3e-6dd68ae11d84",
  "event_type": "HANDOVER_DETECTED",
  "tenant_id": "8a6bdf3e-938c-4664-b59a-95ec100230df",
  "establishment_id": "f0439861-e0ee-4abf-9a45-77b1d00e55d8",
  "box_id": "6422f933-d469-4d1b-a8fa-5863130bf86d",
  "camera_id": "e6b37089-caa6-4702-8a0a-43b02c75f6a0",
  "cv_class": "espresso",
  "confidence": 0.9231,
  "quantity": 1,
  "detected_at": "2026-12-17T10:14:05.221Z",
  "model_version": "model-version-id",
  "evidence": "snapshot-reference"
}
```

`received_at` is assigned by Cloud and is not a TD17 event field. Tenant/site/box/camera IDs in the event are checked against authenticated device assignment and are never trusted as authorization. `batch_id` and envelope layout remain proposals. A successful receipt example (envelope layout **PROPOSED**) is:

```json
{
  "batch_id": "54b76aa0-7198-4b3a-a243-5d262ad7d114",
  "results": [
    {"event_id":"6e8e2f9b-7a3e-4ae1-8f3e-6dd68ae11d84","outcome":"accepted"}
  ]
}
```

Per-event outcomes are `accepted`, `duplicate`, or `rejected` per TD17. Receipt envelope and rejection reason vocabulary remain **PROPOSED**; batch atomicity remains **UNRESOLVED**. Retryable responses must not cause local deletion; duplicate event IDs return the duplicate outcome (R34/R37).

## 9. Frontend–backend contracts

### 9.1 Audience boundaries and common contract

Three audiences are required: Business, Control/SuperAdmin, and machine Device. Human session vs cookie/token, CSRF, MFA UX, and transport deployment details remain unresolved. Every operation has server-side authorization; hiding a UI control is not authorization. Frontend uses a centralized strict TypeScript API client for auth attachment, request/correlation ID, timeout/abort, JSON decoding, and stable error handling. Types should derive from backend OpenAPI/shared contract artifacts; client validation is assistive only.

The `interface-contracts.md` routes are a **PROPOSED** catalogue, and its Redis/interface details do not amend approved requirements. Routes below preserve that proposal class; they are not approved public API.

| Audience / operation | Method and proposed path | Request → response | Authorization, filters, errors |
|---|---|---|---|
| Authentication/session | `POST /api/v1/auth/session`; `DELETE /api/v1/auth/session` | Credentials/MFA challenge → session summary; revoke → empty result | Session mechanism and paths PROPOSED. Rate limiting, MFA, expired/revoked session errors. Never return secret hash. |
| Control tenants | `GET/POST /api/v1/control/tenants`; `GET/PATCH /api/v1/control/tenants/{tenant_id}` | Tenant create/update DTO → tenant summary | SUPER_ADMIN only; paged list; safe 404/403 policy; writes audited. |
| Establishments | `GET/POST /api/v1/business/establishments`; `GET/PATCH /api/v1/business/establishments/{id}` | Name/timezone/status inputs → scoped establishment DTO | Manager assigned-site read/update permissions per R24/R30; Control may manage per policy. Pagination/filter proposal. |
| POS integration | `GET/POST /api/v1/control/integrations`; `POST /api/v1/control/integrations/{id}/test`; `PATCH .../{id}` | Provider/site/config secret write-only inputs → masked integration status | SUPER_ADMIN; tenant/site scope; secrets never returned. Exact workflow/connector admin P20/P26 PROPOSED. Errors include connection/validation failure safely. |
| Products/menu | `GET/POST /api/v1/business/establishments/{id}/products`; `PATCH /.../products/{product_id}`; import path TBD | Product/category/price/composition DTO → product summary | Manager limited to assigned site and approved menu permissions; SuperAdmin manages categories/mapping per source. Cursor/page/filter semantics proposed. |
| Category and CV mapping administration | `GET/POST /api/v1/control/categories`; `GET/PUT /api/v1/control/establishments/{id}/cv-mappings` | Category/mapping DTO → current mapping summary | SUPER_ADMIN for category/CV mapping operations as established by R25/R28. Exact category extension scope/inheritance and routes remain P14/P15 proposals. |
| Product composition | `GET/POST /api/v1/business/establishments/{id}/compositions`; `PATCH /.../compositions/{composition_id}` | Product/category components and quantities → composition summary | Authorized menu managers; expand composition in Cloud before reconciliation (R3). DTO precision and route are proposed. |
| Devices/cameras | `GET/POST /api/v1/control/devices`; `GET/POST /api/v1/control/establishments/{id}/cameras`; `PATCH /.../{camera_id}` | Device/camera/config metadata → safe status DTO | SUPER_ADMIN; no credentials in response; same-establishment device/camera constraint. P16 preview/activation details remain proposed. |
| Model registry/configuration | `GET/POST /api/v1/control/models`; `GET/POST /api/v1/control/establishments/{id}/configurations`; assignment operation TBD | Model metadata/config changes → masked metadata and immutable version summary | SUPER_ADMIN. Model artifact formats/compatibility and config inheritance unresolved (R17–R18, F01/F02). |
| Reconciliation cases | `GET /api/v1/business/establishments/{id}/cases`; `GET /.../cases/{case_id}`; review operation path TBD | Filter status/type/date/cursor → case and evidence summary | Manager only assigned sites; review actions limited by R33.3. P17 review-state details proposed. No client-supplied financial amount. |
| Reports | `GET /api/v1/business/establishments/{id}/reports` | Date range, grouping/filter, cursor → report page and generated time | Manager scope; estimates labelled; size/range/page limits TBD. |
| Notifications | `GET /api/v1/business/notifications`; read/ack action TBD | Cursor/status filters → notification page | Site membership; only approved alert types; delivery/read semantics unresolved. |
| Audit / administration | `GET /api/v1/control/audit` | Actor/action/tenant/time filters → paged safe audit view | SUPER_ADMIN; support/evidence access separately scoped and itself audited. Mask secrets and sensitive payloads. |

### 9.2 M0.1 error envelope and validation

M0.1 adopts the following safe response envelope:

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "Request is invalid",
    "request_id": "8b93f882-822a-496c-90a8-24d4cad5472b",
    "details": [{"field":"timezone","code":"INVALID_TIMEZONE"}]
  }
}
```

No HTTP status mapping for the example error codes is approved. Error code values and mappings remain **PROPOSED/UNRESOLVED**; adopting this envelope changes response structure only and does not approve code values or statuses. Stable codes are intended as machine values; messages are safe and may be localized. Resource concealment, validation rules, and bounds retain their current proposal/unresolved status. Validate scope at server trust boundaries.

## 10. Versioning and compatibility

### 10.1 Source of contract schemas

`packages/contracts/` is the shared contract source. The TD17 CV event schema and fixtures are **PROPOSED validation artifacts** in `schemas/cv-events.v1.schema.json` and `fixtures/cv-events.valid.json` / `fixtures/cv-events.invalid.json`. Proposed ownership: Cloud OpenAPI is generated from FastAPI/Pydantic transport DTOs; versioned Cloud–Edge JSON Schemas and common fixtures live here; Edge Serde types and frontend TypeScript types are generated or validated from those source schemas where practical. Do not hand-maintain duplicate normative DTO definitions in three implementations. Backend validation remains authoritative.

OpenAPI 3.1 is **PROPOSED**; exact OpenAPI version depends on deployed FastAPI/toolchain. Use explicit `schema_version` for event payloads and the TD12 API version namespace for breaking HTTP contracts. Additive optional fields may be compatible only if consumers tolerate them; unknown required major version is rejected with safe stable error. Breaking field meaning/type/removal requires new major, migration plan, consumer rollout and deprecation window. Duration of compatibility/deprecation is unresolved.

### 10.2 Contract evolution and tests

Every published schema has a stable identifier, version, owner, source requirement/decision, status, examples and compatibility notes. Fixtures include valid, boundary, malformed, unauthorized-scope, duplicate/replay, unknown optional field, unsupported major version, and partial receipt cases. Cloud and Edge contract tests validate the same fixtures. OpenAPI breaking-change review and database migration compatibility are required at release. Version compatibility support windows are **UNRESOLVED**. Do not change status of P14–P27 by adding schemas.

### 10.3 Controlled release compatibility — PROPOSED

Cloud must accept and correctly handle every older Edge contract/runtime version that remains supported for deployed Boxes. A newer Cloud release must not require an Edge update before the corresponding Edge rollout is complete; incompatible changes require a new versioned contract and a staged compatibility window. The supported-version window and release channel names are **UNRESOLVED**. Edge checks compatibility against Cloud before applying an update. Reuse the existing versioned configuration delivery to Edge; no second configuration channel is proposed.

## 11. Reliability, security, and observability

| Concern | Baseline requirement | Proposed implementation details / gaps |
|---|---|---|
| Human/device auth | Server-side authorization, separate machine identity, MFA required for both MVP roles (R24), device identity and secret protection (R35/R36). | Session and device credential protocols, rotation ceremony, revocation propagation, expiry and CSRF remain decisions. |
| Tenant isolation | Backend, database, and storage isolation (R22); site scope from authorized context. | Composite tenant FKs, repository scopes, PostgreSQL RLS defense in depth, storage path policy. Validate via negative tests. |
| Secrets | Scoped, encrypted/protected, revocable, masked, absent from logs/API responses (R35). | Secret manager/encryption scheme, key rotation and provider credential write-only UX need implementation/security decision; never place secrets in JSONB/audit. |
| Transport | Public and Edge communication via TLS; Edge initiates connections; no direct Edge-to-POS/PostgreSQL (TD7, TD12, TD31/32). | Minimum TLS version and certificate policy must follow applicable current security decision; TD30 TLS 1.2 value remains proposal-linked. |
| Provenance | Source/event and receipt timestamps, source identity, camera/site/device/model refs, audit (R33/R34). | Correlation ID propagation and log field conventions proposed; clock skew policy unresolved. |
| Offline and recovery | Edge local durable queue and idempotent resync; outage must not produce false anomaly (R6/R37). | Capacity, retry schedule, poison event, queue-full degradation and synchronization horizon need decisions. |
| Monitoring | Monitor API/DB/worker/POS/device/camera/model/sync and operational issues (R38, TD8). | Numeric thresholds unresolved; two camera target and performance are unvalidated. No implied SLA. |
| Errors/logging | Safe typed errors, no stack/SQL/credential/provider secret leak. | Correlation IDs and redaction catalog proposed; audit events separate from diagnostic logs. |
| Backup/restore | R39 backup and restoration direction/targets. | Must exercise measured RPO/RTO on deployment; this document contains no evidence of achieved objectives. |

Release packages and runtime configuration use separate controls. The internal SuperAdmin dashboard can change existing runtime settings and scoped entitlements, but does not author or upload executable code and does not execute code on Cloud or Edge. CI builds, tests, and deploys code. Runtime/API behavior listed here remains **PROPOSED** unless independently established by the controlled source.

## 12. Unresolved decisions

The following decisions remain open in the governing source. The suggested decision is a next step only, not approval. Unless otherwise specified, the approval owner is the product founder; security/DBA/operations owners advise within their domain.

| ID | Question and impact | Affected entities/interfaces | Options/consequence | Recommended next decision / owner |
|---|---|---|---|---|
| U01 / F03 | Matching time direction, event-time horizon (≤30-minute cap), source completeness watermark and clock skew. False positives or indefinite pending. | POS/CV source, recon run/case, ingestion contract | Fixed windows vs source watermarks; late data can revise or not revise outcomes. | Approve deterministic event-time and watermark policy; founder + POS/Edge leads. |
| U02 / F04 | Competing CV observations vs POS line allocation, tie-break, concurrency and partial allocation. | Candidate match/allocation, reconciliation transaction | Whole-line matching vs quantity allocation; schema uniqueness depends on choice. | Approve allocation unit and deterministic algorithm, then locking/constraint design; founder + Cloud lead. |
| U03 / F08 | Partial quantities, partial refunds/voids and precedence of later corrections. | POS adjustment, allocation, anomaly amount | Line-level state vs append-only deltas; financial history differs. | Specify provider-normalized adjustment semantics and post-handover outcomes; founder + POS lead. |
| U04 / F05/F15 | Late arrivals, replay, configuration changes, service close and finalization for confirmed anomalies. | Recon run/case, config version, audit, reports | Freeze vs audited recomputation/correction revision; reports need historical semantics. | Define close/finalization and correction lifecycle without turning confirmed anomalies into `UNRESOLVED`; founder. |
| U05 / F06 | Tolerance budget scope/consumption/reuse and financial treatment. | Config, recon allocation/amount | Per-event vs daily/category budget; affects amount and anomaly classification. | Choose budget accounting semantics and history; founder. |
| U06 / F01/F10 | Mapping/category ownership, tenant vs establishment inheritance, category extension and 90% connector mapping proposal. | Category/product/map/configuration version, onboarding | Explicit site-owned mapping vs inherited template; incomplete mapping may block readiness or yield `DATA_INCOMPLETE`. | Decide scope and effective-version rules; reconcile P15/P26 with mandatory per-class mapping; founder. |
| U07 / F07 | Camera coverage definition, partial outage and POS freshness/completeness gates. | Camera health, source watermark, POS-only case | Site-wide vs camera/zone/time interval gate; false `POS_NOT_HANDED_OVER` risk. | Define minimum coverage evidence and outage behavior; founder + Edge/POS leads. |
| U08 / F09 | R15 operational alert denominator, window, sample minimum, repeat/recovery. | Health metrics, notifications | Daily percentage/window variants affect noisy or missed alerts. | Set metric/window using pilot data; founder + operations. |
| U09 / F11 | Privacy, snapshots/raw POS/CV retention, tenant closure/export/deletion/legal hold, backup expiry. | Evidence refs, source events, audit, backups, object storage | Retention schedule requires legal review; do not infer CNDP compliance. | Approve reviewed retention/deletion matrix before pilot; founder + counsel/privacy owner. |
| U10 / F12/F14 | Hosting, Edge capacity, scheduler policy and performance targets. | Deployment, worker, inference scheduler, monitoring | Benchmark on target hardware; round-robin remains proposal. | Record reproducible benchmarks and operational thresholds; founder + engineering/operations. |
| U11 / F13 | Limited operating mode during POS outage. | POS integration, recon gates, API status | Queue observations only vs other limited operation; must not create false anomalies. | Define user-visible mode and resume semantics; founder. |
| U12 / F02 | ONNX opset/toolchain, `.pt` conversion and `.engine` runtime compatibility. | Model registry, artifact delivery, Edge engine | ONNX-only runtime vs approved additional backend; unsupported format risks deployment. | Approve supported artifact matrix and validation/conversion path; founder + Edge lead. |
| U13 / P18/P27 | Device pairing/auth headers, credential rotation, error-code values/HTTP mapping, replay prevention, limits, heartbeat schedule. | Credential, sync, health, Cloud–Edge APIs | M0.1 outer error envelope is adopted; exact codes/mappings and TD30/P27 values retain current proposal/unresolved status. | Approve remaining contract/security profile and test vectors; founder + security/Edge leads. |
| U14 / P20–P26 | POS connector module/runtime, normalized schema, webhooks/polling, freshness, capabilities, retry, admin and raw data handling. | Integration, POS source, worker and Control API | Details are proposals; provider API variability affects completeness. | Review P20–P26 individually against provider evidence; founder + POS lead. |
| U15 | Background-worker execution and scheduling infrastructure. | Outbox/job records, POS sync, reconciliation, notification | In-process worker, scheduler or external coordination choices affect operations; do not infer mandatory Redis/broker. | Decide after workload/ops needs and deployment review; engineering/operations. |
| U16 | Human sessions, frontend auth storage/CSRF, pagination limits, route names and error codes. | Identity, Web APIs, OpenAPI | Cookie/token and route alternatives; changes affect client security/compatibility. | Security-reviewed API contract approval before implementation; founder + security/frontend. |
| U17 | Database physical schema, RLS role/context policy, partition/index layout and retention execution. | All Cloud tables/repositories | RLS is defense in depth; schema/indexes need DBA/query evidence. | Review logical model and threat model, then approve physical schema/migrations; DBA/security. |
| U18 | Source document version and conflicting/absent governance material. | All traceability and decisions | V3.7 filename declares V3.6-R1; Decision Packs 01/01A absent; no standalone ADR found. | Confirm canonical version and provide missing source records; documentation owner/founder. |
| U19 | Production rollout approval and whether it requires a second approver. | `release.rollout`, rollout Control API, audit | Single operator vs independent second approval affects release authority and emergency handling. | Define approval policy, exceptions, and audit evidence; product founder + security/operations. |
| U20 | Names and meaning of release channels. | `release.release`, `release.rollout` | Channel names and promotion path affect targeting and compatibility. | Approve channel vocabulary and promotion rules; product founder + release operator. |
| U21 | Default state for newly shipped feature flags and entitlements. | `control.feature_flag`, `control.entitlement` | Default enabled/disabled changes tenant exposure. | Approve default and inheritance behavior; product founder. |
| U22 | Rollback behavior where a release or feature has already written data. | Rollout, data migrations, affected domain entities | Revert, forward-fix, or preserve writes; data may not be reversible. | Define per-change rollback and forward-recovery policy; product founder + Cloud/DBA. |
| U23 | Retention period and retirement rules for old releases and artifacts. | `release.release`, `release.release_artifact` | Storage, rollback availability, and security exposure differ. | Approve retention and deletion/retirement controls; product founder + operations/security. |
| U24 | Edge package signing scheme. | `release.release_artifact`, Edge updater; TD15, R18.2, R35, F02 | Scheme, key custody, rotation, revocation, and verification profile are unspecified. | Select and threat-review a signing scheme while preserving TD15 checksum/signature verification; product founder + security/Edge. |
| U25 | Which people or roles may act as platform operator. | Platform permissions, Control API, audit | Role assignment, separation from tenant roles, and emergency access are unspecified. | Define least-privilege operator permissions, assignment, revocation, and audit; product founder + security. |

## 13. Requirements traceability

### 13.1 Rule and decision mapping

The matrix maps approved requirement groups to candidate design artifacts; it is not a claim of implementation or test completion. The controlled document's rule-by-rule acceptance matrix remains canonical for detailed assertions.

| Source IDs / status | Design coverage in this document | UML | Required test evidence / gap |
|---|---|---|---|
| R1–R4 APPROVED | Cloud reconciliation; category mapping; neutral anomaly/status semantics; `recon.case`, candidate allocations | ERD reconciliation; reconciliation sequence; case state | Rule fixtures, status separation and no fraud language. Matching details remain blocked by F03–F06/F15. |
| R5–R7 APPROVED; P20–P26 PROPOSED | POS integration module, provider adapter, ticket/line/adjustment entities | Cloud components; source ERD | Provider contract fixtures, outage and no-false-absence tests. Hub schema, freshness and retries proposal-only. |
| R8–R13 APPROVED with named unresolved details | Run/case/candidate allocation, service-date and correction concepts | Reconciliation ERD/sequence and case state | No duplicate allocation, thresholds and gates; finalization/partial allocation tests require F03–F08/F15. |
| R14–R18 APPROVED direction; P14–P19 details PROPOSED | CV observation, model/config/device entities, Edge traits | Edge component; source ERD; config sequence | Per-camera isolation, confidence/category handling, model compatibility; inheritance/format unresolved. |
| R19–R21 APPROVED | Decimal amounts, frozen alert amount, reporting queries | Reconciliation ERD | Decimal/reference-price fixtures; history and report correction semantics require decisions. |
| R22–R26 APPROVED | tenant/org/membership, authz, RLS proposal, support grant, lifecycle | Identity/org ERD; authentication sequence | Cross-tenant API/DB/storage tests, MFA and access audit; session mechanism unresolved. |
| R27–R31 APPROVED | immutable config/menu history, product/category/composition model | Device/catalog ERDs; configuration sequence | Versioning, independent menu copy, no destructive history; CV scope unresolved. |
| R32–R35 APPROVED | notification, audit, evidence, idempotency, UTC and secret controls | Ops ERD; CV ingestion sequence | duplicate alert, append-only audit, masking, timestamp and access controls. |
| R36–R39 APPROVED | Cloud/Edge split, durable local queue, health, backup direction | Context/component/deployment/sync diagrams | offline restart/ack tests; measured backup/restore; threshold/capacity values unresolved. |
| TD1–TD7, TD9–TD11 APPROVED baseline | deployment/security/database architecture references; no new infrastructure mandated | Deployment/component diagrams | Deployment validation against approved target; site/scale evidence. |
| TD8 APPROVED direction; thresholds UNRESOLVED | monitoring/health interfaces | Edge and Cloud components | Threshold selection pending pilot/measurement. |
| TD12–TD18 APPROVED direction; P14–P19-linked details PROPOSED | Cloud–Edge protocol operations, device/config/observation entities | Cloud–Edge, sync, ingestion, Edge diagrams | Contract compatibility and device auth; exact paths/auth/limits remain open. |
| TD19–TD30 PROPOSED where dependent P20–P27 | POS adapter and API examples are illustrative | Cloud component, source ERD | Must not test proposed values as normative until approved. |
| TD31–TD32 APPROVED deployment direction, subject to site feasibility | Edge network and local RTSP boundary | Deployment/context diagrams | Site outbound HTTPS/local RTSP/firewall checklist. |
| ADR-EDGE-002 APPROVED direction only | one shared ONNX session, isolated camera pipelines/tracking, bounded initial concurrency | Edge component and deployment | Reproducible benchmark matrix required; no capacity claim. |
| P1–P13 historical proposal register | Only where independently incorporated into R rules; not used to elevate status | N/A | Preserve original statuses and traceability; P12 values require source/status review. |
| P14–P27 PROPOSED | Route/schema/model/category details marked proposed in relevant sections | API/ERD diagrams labelled proposed | Approval individually; F16. |
| F01–F16 UNRESOLVED decisions | U01–U18 include their material dependencies; F references preserved | Relevant sequence/state/ERDs | Founder/owner decisions required before dependent implementation. |
| P28 PROPOSED; U19–U25 UNRESOLVED | Platform control plane and controlled releases; staged rollout; additive entity proposals; Edge update safeguards | Platform Operations ERD | No business-rule change or implementation authorization; all stages and details remain proposed/deferred as stated in §16. |

### 13.2 Design without approved source

UUID physical keys, proposed PostgreSQL namespaces, individual table/field names, composite foreign keys, RLS policy shape, indexes, route examples, error-code values/mappings, JSON schemas, generated TypeScript strategy, background outbox pattern, and most Rust/Python method signatures are design proposals. M0.1 adopts the `error` envelope shape; that does not approve code values or HTTP mappings. These details are mapped to relevant requirements above but are not directly prescribed by them. No design element is intended to create new business behavior.

## 14. Test and validation boundaries

This is a documentation-only deliverable; no application tests were added or run. Future implementation validation should include:

1. **Cloud domain:** rule-by-rule fixtures from the controlled acceptance matrix; Decimal financial calculations; status dimension separation; no duplicate allocations; no anomaly on POS outage; late POS and correction cases only after decisions.
2. **Database:** migrations on empty and prior schema; tenant-consistent FK constraints; RLS negative tests and pooled context isolation; transaction rollback coupling audit/outbox; idempotency unique constraints; realistic query plans for proposed indexes.
3. **API/contracts:** OpenAPI validation; shared JSON Schema fixtures; request/response compatibility; duplicate, malformed, wrong-tenant, unsupported-version and partial receipt tests; stable safe errors.
4. **POS adapters:** recorded provider fixtures, outage/recovery, webhook duplicates/out-of-order, line lifecycle, provider capability gaps and secret redaction. P22–P25 values remain non-normative.
5. **Edge:** SQLite crash/reopen durability, unacknowledged retention, duplicate acknowledgement, bounded queue behavior, independent camera failure, cancellation/shutdown, shared inference-session safety, offline recovery.
6. **Frontend:** strict DTO decode, auth expiry/error mapping, no client-supplied authority/financial values, assigned-site access, route-level role behavior.
7. **Operations:** backup restore exercises and measured RPO/RTO; representative Edge benchmarks required by ADR-EDGE-002; monitoring threshold calibration remains open.

## 15. Source inventory and known gaps

### 15.1 Sources inspected

- Root `AGENTS.md` and `README.md`.
- Governing `references/RADA_COFFEE_FINAL_BUSINESS_RULES_V3.7.md` (1407 lines; identifies as V3.6-R1), including business rules, technical decisions, status registers, unresolved decisions, traceability, architecture and ADR-EDGE-002 material.
- `docs/architecture/README.md`, `docs/architecture/interface-contracts.md`, and `docs/decisions/README.md`.
- All existing `docs/architecture/uml/*.puml` and `docs/architecture/uml/validation-report.md`.
- `services/cloud-api/README.md`, `services/edge-runtime/README.md`, `apps/web/README.md`, `packages/contracts/README.md`.

No standalone ADR file was present in `docs/decisions`; ADR-EDGE-002 appears embedded in the governing specification. The controlled source says Decision Pack 01 and 01A were not present. No separate technical/business requirement register was found beyond R1–R39, TD1–TD32, P1–P27, F01–F16 and the embedded acceptance/traceability material. This architecture addendum adds P28 PROPOSED and U19–U25 UNRESOLVED only; it does not change the controlled source's identifier inventory. No application source implementation was inspected because this task is architecture/documentation-only and README/source inventory provided the relevant ownership boundaries.

### 15.2 Contradictions and limits

- Filename `V3.7.md` versus document title/baseline `V3.6-R1`; source itself declares the latter. This design cites both and does not rename or resolve canonical version.
- An earlier `docs/architecture/README.md` governing-source link targeted an archived V3.6 filename; it now links to the designated V3.7 filename. The filename/document-title mismatch remains unresolved as required.
- `interface-contracts.md` proposes `/api/v1/devices/...` paths that differ from TD12's `/api/edge/v1` namespace and route list. TD12 is retained as the approved interface direction; detailed DTOs, credentials, limits, and error semantics remain open.
- Embedded architecture text says each client may have its own model/categories, while R23.2 specifies establishment-owned operational configuration; F01 records inheritance unresolved. Establishment scope is retained as approved baseline; no tenant inheritance is assumed.
- TD12/TD30 provide a direction-level route set and examples; payload, authentication, response, and retry details still require a canonical reviewed contract.
- The interface catalogue asserts Redis-based worker coordination in its opening text; TD5 supports Redis as transient coordination/cache but does not make every proposed worker or deployment detail approved. This document does not require Redis.
- Source says no Decision Pack 01/01A and lacks a standalone ADR record; their contents are not fabricated.

Requirements without implementation-ready design include deterministic match/allocation and partial quantities; event watermark/finalization and late correction; refund/void partial precedence; tolerance consumption; camera coverage and POS freshness gates; mapping inheritance and retroactive reevaluation; anomaly close lifecycle; R15 operational alert denominator; POS outage limited mode; model format/compatibility; privacy/retention/deletion/export; exact sync recovery limits; capacity/performance thresholds; canonical Cloud–Edge route/auth/schema; and worker scheduling infrastructure. See §12 and governing F01–F16.

## 16. Platform control plane and controlled releases — PROPOSED

**Traceability:** P28 PROPOSED; U19–U25 UNRESOLVED. This addendum is architecture guidance only. It does not amend the governing business rules, promote P14–P27, alter approved tables, or authorize implementation.

### 16.1 Principles

- **Runtime control:** the internal SuperAdmin dashboard may enable or disable existing features, set tenant or establishment entitlements, manage runtime configuration and thresholds, manage platform permissions, and pause or roll back a release. Tenant/site scope is authorized server-side.
- **New code:** CI builds, tests, and deploys code. Code changes remain backward-compatible for supported consumers, ship disabled, and are activated per tenant through staged rollout. The dashboard does not author or upload executable code and never executes code on Cloud or Edge.
- **UI changes:** use approved components and feature flags; do not accept arbitrary code, templates, scripts, or component definitions from runtime configuration.
- **Separated authority:** platform permissions are separate from tenant roles. Tenant users cannot access platform controls, including through direct API calls. SuperAdmin authentication and audit requirements already established in R24/R25/R33 remain in force; the specific platform-operator role and grants are U25.

### 16.2 Staged delivery — PROPOSED

Stages are sequential; later stages must not be pulled into an earlier delivery. Stage completion does not approve unresolved details.

| Stage | Scope and status |
|---|---|
| S1 | Requirements and architecture documentation only. **PROPOSED**; this addendum records the scope. |
| S2 | With the first Cloud release: feature flags, tenant entitlements, platform permissions, and audit reuse. **PROPOSED**. |
| S3 | With the first deployed Edge Box: release registry, staged rollout, rollback, compatibility checks, and Edge self-update. **PROPOSED**, consistent with the narrower approved TD15 update direction. |
| S4 | Configurable navigation and module registry. **DEFERRED**; do not implement unless scope is reopened. |

### 16.3 Edge update safeguards — PROPOSED

Edge receives signed packages, verifies them before installation, keeps the previous version, runs a health check after switching, and automatically rolls back on validation failure or post-switch degradation. Updates apply when the Box is online and outside service hours, consistent with R13/TD15; the existing TD15 SuperAdmin-forced update exception remains applicable. Cloud compatibility is checked before application. These are proposals aligned with TD15's existing checksum/signature validation, local validation, previous-version retention until confirmation, automatic rollback, and status reporting. Do not select a signing scheme: it remains **UNRESOLVED** (U24; TD15, R18.2, R35, F02).

### 16.4 Database release safety — PROPOSED

Use expand-then-contract migrations for rolling compatibility: add compatible schema first, deploy consumers/producers that tolerate both states, migrate data where required, then remove obsolete structures only after supported versions no longer depend on them. A rollback plan must preserve data; use a forward correction when destructive reversal cannot safely restore writes. Exact rollback behavior after data has been written remains **UNRESOLVED** (U22). No migrations are specified here.

### 16.5 Decisions and limits

Release channel names, flag default state, retention of old releases, second-approver production rollout policy, and platform-operator authority remain **UNRESOLVED** as U19–U25. No payload schemas or new Edge configuration protocol are defined. Continue using the existing versioned configuration delivery in §8/TD12. U19–U25 are not a promotion of any proposed item to approved status.
