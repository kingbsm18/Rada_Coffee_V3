# UML validation report

**Status:** PlantUML syntax rendering was not performed. Java is installed, but no PlantUML executable/JAR or project-local renderer was found via PATH/repository inspection. No syntax-render success is claimed.

ERD discovery for ARCH-DESIGN-002: the six `erd-*.puml` files listed below were present in the working tree as untracked files before this task. No copies were found in ignored files, tracked paths, available branch trees, or available history. The fetched remote refs could not be refreshed because `.git/FETCH_HEAD` is read-only. These existing files were preserved and aligned with the proposed dictionary; they were not recreated.

Available diagram files:

The existing `erd-operations.puml` includes P28 platform-control and release entities as PROPOSED; entitlement scope is tenant/establishment, while release and compatibility records are platform-scoped. The signature scheme remains UNRESOLVED. PlantUML rendering was not performed for these additions.

ARCH-FIX-003 updates `erd-device-configuration.puml` and `erd-pos-menu.puml` to show full tenant/tenant-site parent keys as PROPOSED and reserve partial indexes for business uniqueness. Platform/tenant model and category references are shown as separate nullable FKs with proposed scope checks. PlantUML syntax rendering was not performed; structural text checks remain the available validation.

- system-context.puml
- component.puml
- cloud-components.puml
- edge-components.puml
- cloud-edge-communication.puml
- package.puml
- class-interface.puml
- deployment.puml
- sequence-cv-ingestion.puml
- sequence-reconciliation.puml
- sequence-config-sync.puml
- state-business-case.puml
- state-device-sync.puml
- state-command.puml
- erd-overview.puml
- erd-identity-organization.puml
- erd-device-configuration.puml
- erd-pos-menu.puml
- erd-observation-reconciliation.puml
- erd-operations.puml
- sequence-authentication.puml
- sequence-frontend-backend.puml

Manual structural checks: every `.puml` source has one `@startuml` and one `@enduml`; each source is non-empty. ERDs are domain-split and label proposed/unresolved relationships. Diagrams consistently show Cloud as reconciliation authority, Edge local CV and durable offline queue, REST/HTTPS communication, and no direct Edge-to-POS or Edge-to-PostgreSQL dependency. Reconciliation lifecycle avoids converting confirmed anomalies to `UNRESOLVED`. New route/DTO details remain proposed unless specifically established by TD12. PlantUML parser/render validation remains unavailable.
