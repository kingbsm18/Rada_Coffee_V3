# RADA Coffee V3

RADA Coffee V3 is a software product organized as a monorepo for its web frontend, cloud API, edge runtime, shared contracts, and infrastructure.

## Components

- `apps/web`: Next.js and TypeScript frontend.
- `services/cloud-api`: Python and FastAPI cloud service, with PostgreSQL as its database.
- `services/edge-runtime`: Rust and Tokio edge service for camera and video processing, inference, tracking, local persistence, and cloud sync.
- `packages/contracts`: shared contracts for communication between components.
- `infrastructure`: Docker Compose configuration and supporting scripts.

See `docs/` for project documentation and `references/` for preserved source material.
