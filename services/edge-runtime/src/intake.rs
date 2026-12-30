//! Turns one detector output line into a TD17 CV event.
//!
//! Detectors (any language, any model) print one JSON object per line. Identity
//! (tenant, site, box) comes from provisioning, never from the detector.

use crate::config::Identity;
use chrono::DateTime;
use serde::Deserialize;
use serde_json::{json, Value};
use uuid::Uuid;

pub const SCHEMA_VERSION: &str = "rada.cv.events/v1"; // exact value PROPOSED (spec 8.3)

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Detection {
    camera_id: Uuid,
    cv_class: String,
    confidence: f64,
    quantity: u32,
    detected_at: String,
    model_version: String,
    evidence: Option<String>,
}

pub struct BuiltEvent {
    pub event_id: Uuid,
    pub payload: String,
}

pub fn build_event(line: &str, identity: &Identity) -> Result<BuiltEvent, String> {
    let d: Detection = serde_json::from_str(line).map_err(|e| format!("invalid detection: {e}"))?;
    if d.cv_class.trim().is_empty() || d.model_version.trim().is_empty() {
        return Err("cv_class and model_version must not be empty".into());
    }
    if !(0.0..=1.0).contains(&d.confidence) {
        return Err("confidence must be between 0 and 1".into());
    }
    if d.quantity < 1 {
        return Err("quantity must be at least 1".into());
    }
    let parsed = DateTime::parse_from_rfc3339(&d.detected_at)
        .map_err(|_| "detected_at must be an RFC 3339 timestamp".to_string())?;
    if parsed.offset().local_minus_utc() != 0
        || !(d.detected_at.ends_with('Z') || d.detected_at.ends_with("+00:00"))
    {
        return Err("detected_at must be UTC".into());
    }
    let event_id = Uuid::new_v4();
    let mut event = json!({
        "schema_version": SCHEMA_VERSION,
        "event_id": event_id,
        "event_type": "HANDOVER_DETECTED",
        "tenant_id": identity.tenant_id,
        "establishment_id": identity.establishment_id,
        "box_id": identity.box_id,
        "camera_id": d.camera_id,
        "cv_class": d.cv_class,
        "confidence": d.confidence,
        "quantity": d.quantity,
        "detected_at": d.detected_at,
        "model_version": d.model_version,
    });
    if let Some(evidence) = d.evidence {
        event["evidence"] = Value::String(evidence);
    }
    Ok(BuiltEvent { event_id, payload: event.to_string() })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn identity() -> Identity {
        Identity { tenant_id: Uuid::new_v4(), establishment_id: Uuid::new_v4(), box_id: Uuid::new_v4() }
    }

    fn line(overrides: &[(&str, Value)]) -> String {
        let mut v = json!({
            "camera_id": Uuid::new_v4(), "cv_class": "espresso", "confidence": 0.92,
            "quantity": 1, "detected_at": "2026-12-17T10:14:05.221Z", "model_version": "m1"
        });
        for (k, val) in overrides {
            if val.is_null() { v.as_object_mut().unwrap().remove(*k); } else { v[*k] = val.clone(); }
        }
        v.to_string()
    }

    #[test]
    fn builds_a_td17_event_with_identity_from_provisioning() {
        let id = identity();
        let built = build_event(&line(&[]), &id).unwrap();
        let v: Value = serde_json::from_str(&built.payload).unwrap();
        assert_eq!(v["schema_version"], SCHEMA_VERSION);
        assert_eq!(v["event_type"], "HANDOVER_DETECTED");
        assert_eq!(v["box_id"], id.box_id.to_string());
        assert_eq!(v["tenant_id"], id.tenant_id.to_string());
        assert_eq!(v["event_id"], built.event_id.to_string());
        assert!(v.get("evidence").is_none());
    }

    #[test]
    fn keeps_optional_evidence() {
        let built = build_event(&line(&[("evidence", json!("snap-1"))]), &identity()).unwrap();
        assert!(built.payload.contains("\"evidence\":\"snap-1\""));
    }

    #[test]
    fn rejects_contract_violations() {
        let id = identity();
        for bad in [
            line(&[("confidence", json!(1.5))]),
            line(&[("confidence", json!("0.9"))]),
            line(&[("confidence", json!(true))]),
            line(&[("quantity", json!(0))]),
            line(&[("quantity", json!(1.5))]),
            line(&[("detected_at", json!("2026-12-17T10:14:05+01:00"))]),
            line(&[("detected_at", json!("2026-12-17 10:14:05"))]),
            line(&[("cv_class", json!(""))]),
            line(&[("camera_id", json!("not-a-uuid"))]),
            line(&[("model_version", Value::Null)]),
            line(&[("tenant_id", json!(Uuid::new_v4()))]), // identity can never come from the detector
            line(&[("category", json!("coffee"))]),
            "not json".to_string(),
        ] {
            assert!(build_event(&bad, &id).is_err(), "should reject: {bad}");
        }
    }
}
