# Edge runtime

Rust. Takes detections from any detector, queues them durably in SQLite and syncs them to the Cloud
(`POST /api/edge/v1/events`). It observes, stores and syncs only; it never does POS matching,
category mapping, anomaly classification or financial calculation.

```bash
export RADA_EDGE_CLOUD_URL=https://cloud.example   # https only (http needs RADA_EDGE_ALLOW_INSECURE=1)
export RADA_EDGE_DEVICE_TOKEN=rdc_...              # printed once by `rada_cloud.devices provision-box`
export RADA_EDGE_TENANT_ID=... RADA_EDGE_ESTABLISHMENT_ID=... RADA_EDGE_BOX_ID=...
export RADA_EDGE_DB_PATH=/var/lib/rada-edge/queue.sqlite

python detector.py | rada-edge run                       # live
rada-edge run --exit-when-drained < detections.jsonl     # replay detections from recorded footage
rada-edge status                                         # {"pending":..,"delivered":..,"quarantined":..}
```

## Detector output (one JSON object per line)

`camera_id` (a camera registered on this box), `cv_class`, `confidence` (0-1), `quantity` (>=1),
`detected_at` (UTC, RFC 3339), `model_version`, optional `evidence`. Unknown fields are rejected.
Identity (tenant, site, box) comes from provisioning, never from the detector. Each accepted line
gets a stable `event_id` that is persisted before anything is uploaded.

## Delivery guarantees

- `append` returns only after the event is on disk (SQLite WAL, `synchronous=FULL`).
- Only an explicit `accepted` or `duplicate` receipt marks an event delivered. Network errors, 401,
  429 and 5xx keep everything queued and back off (1 s doubling to 60 s).
- `rejected` events are quarantined with the Cloud's reason. Nothing is ever deleted.
- A 413/422/400 halves the batch; a single event the Cloud still refuses is quarantined.

## Provisional / not built

Plain threads and `ureq` are used for this first slice instead of Tokio/Reqwest/SQLx; the `Store` and
`Transport` boundaries make that swappable. Not built: camera capture and inference, config fetch,
heartbeat, commands, snapshots, self-update, retention of delivered events (unresolved in the spec),
signal handling (the queue is crash-safe by design).
