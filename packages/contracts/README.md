# Shared contracts

Versioned wire schemas and their fixtures live in `schemas/` and `fixtures/`.
`cv-events.v1.schema.json` is a **PROPOSED validation artifact** for the event
fields governed by TD17; its event fields do not approve the batch envelope,
`batch_id`, or `configuration_version`. `fixtures/cv-events.valid.json` is a
valid event and `fixtures/cv-events.invalid.json` contains individually
invalid events with their intended validation reasons. TD17 and the governing
business rules remain authoritative.

Shared contracts used by the repository's components live here.
