//! Uploads queued events to the Cloud and settles them from the receipt.
//!
//! Rules: only an explicit `accepted` or `duplicate` receipt removes an event from the pending
//! queue. Network errors, auth failures and server errors keep everything pending. Nothing is
//! ever deleted; rejected events are quarantined with the Cloud's reason.

use crate::store::Store;
use serde_json::{json, Value};
use std::time::Duration;
use uuid::Uuid;

pub trait Transport {
    /// Returns the HTTP status and the JSON body when there is one.
    fn post_events(&self, body: &Value) -> Result<(u16, Option<Value>), String>;
}

pub struct UreqTransport {
    url: String,
    token: String,
    agent: ureq::Agent,
}

impl UreqTransport {
    pub fn new(cloud_url: &str, token: &str) -> UreqTransport {
        let agent = ureq::AgentBuilder::new().timeout(Duration::from_secs(30)).build();
        UreqTransport { url: format!("{cloud_url}/api/edge/v1/events"), token: token.to_string(), agent }
    }
}

impl Transport for UreqTransport {
    fn post_events(&self, body: &Value) -> Result<(u16, Option<Value>), String> {
        let request = self
            .agent
            .post(&self.url)
            .set("Authorization", &format!("Bearer {}", self.token));
        match request.send_json(body) {
            Ok(r) => Ok((r.status(), r.into_json().ok())),
            Err(ureq::Error::Status(code, r)) => Ok((code, r.into_json().ok())),
            Err(e) => Err(e.kind().to_string()), // kind only: never echo URLs or headers
        }
    }
}

#[derive(Debug, PartialEq, Eq)]
pub enum Step {
    Idle,
    Progress { delivered: usize, quarantined: usize },
    Retry(Duration),
}

pub struct Syncer<'a> {
    store: &'a Store,
    transport: &'a dyn Transport,
    max_batch: usize,
    batch: usize,
    backoff_secs: u64,
}

impl<'a> Syncer<'a> {
    pub fn new(store: &'a Store, transport: &'a dyn Transport, max_batch: usize) -> Syncer<'a> {
        Syncer { store, transport, max_batch, batch: max_batch, backoff_secs: 1 }
    }

    fn retry(&mut self) -> Step {
        let wait = self.backoff_secs;
        self.backoff_secs = (self.backoff_secs * 2).min(60);
        Step::Retry(Duration::from_secs(wait))
    }

    pub fn step(&mut self) -> Step {
        let pending = match self.store.pending(self.batch) {
            Ok(p) => p,
            Err(e) => {
                eprintln!("sync: local store error: {e}");
                return self.retry();
            }
        };
        if pending.is_empty() {
            return Step::Idle;
        }
        let events: Vec<Value> = pending
            .iter()
            .filter_map(|p| serde_json::from_str(&p.payload).ok())
            .collect();
        let body = json!({ "batch_id": Uuid::new_v4(), "events": events });
        match self.transport.post_events(&body) {
            Err(kind) => {
                eprintln!("sync: network error ({kind}); {} events stay queued", pending.len());
                self.retry()
            }
            Ok((200, Some(receipt))) => self.settle_receipt(&receipt),
            Ok((401 | 403, _)) => {
                eprintln!("sync: Cloud rejected the device credential; events stay queued");
                self.backoff_secs = 60;
                self.retry()
            }
            Ok((status @ (400 | 413 | 422), _)) => {
                if pending.len() > 1 {
                    self.batch = (pending.len() / 2).max(1);
                    Step::Retry(Duration::ZERO)
                } else {
                    let reason = format!("cloud refused the request (HTTP {status})");
                    let ids = vec![pending[0].event_id.clone()];
                    self.store.settle(&ids, "quarantined", Some(&reason)).ok();
                    Step::Progress { delivered: 0, quarantined: 1 }
                }
            }
            Ok((status, _)) => {
                eprintln!("sync: Cloud answered HTTP {status}; events stay queued");
                self.retry()
            }
        }
    }

    fn settle_receipt(&mut self, receipt: &Value) -> Step {
        let Some(results) = receipt["results"].as_array() else { return self.retry() };
        let mut delivered = Vec::new();
        let mut quarantined: Vec<(String, String)> = Vec::new();
        for r in results {
            let Some(id) = r["event_id"].as_str() else { continue };
            match r["outcome"].as_str() {
                Some("accepted") | Some("duplicate") => delivered.push(id.to_string()),
                Some("rejected") => {
                    let reason = r["reason"].as_str().unwrap_or("REJECTED").to_string();
                    quarantined.push((id.to_string(), reason));
                }
                _ => {} // unknown outcome: leave pending
            }
        }
        if self.store.settle(&delivered, "delivered", None).is_err() {
            return self.retry();
        }
        for (id, reason) in &quarantined {
            self.store.settle(std::slice::from_ref(id), "quarantined", Some(reason)).ok();
        }
        self.backoff_secs = 1;
        self.batch = (self.batch * 2).min(self.max_batch);
        Step::Progress { delivered: delivered.len(), quarantined: quarantined.len() }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    struct Fake(RefCell<Vec<Result<(u16, Option<Value>), String>>>, RefCell<Vec<usize>>);
    impl Fake {
        fn new(mut replies: Vec<Result<(u16, Option<Value>), String>>) -> Fake {
            replies.reverse();
            Fake(RefCell::new(replies), RefCell::new(vec![]))
        }
    }
    impl Transport for Fake {
        fn post_events(&self, body: &Value) -> Result<(u16, Option<Value>), String> {
            self.1.borrow_mut().push(body["events"].as_array().unwrap().len());
            self.0.borrow_mut().pop().expect("unexpected extra request")
        }
    }

    fn store_with(n: usize) -> Store {
        let dir = std::env::temp_dir().join(format!("rada-edge-sync-{}", Uuid::new_v4()));
        std::fs::create_dir_all(&dir).unwrap();
        let s = Store::open(dir.join("q.sqlite").to_str().unwrap()).unwrap();
        for i in 0..n {
            s.append(&format!("e{i}"), &json!({ "event_id": format!("e{i}") }).to_string()).unwrap();
        }
        s
    }

    fn receipt(results: Vec<(&str, &str, Option<&str>)>) -> Result<(u16, Option<Value>), String> {
        let rs: Vec<Value> = results
            .into_iter()
            .map(|(id, outcome, reason)| json!({ "event_id": id, "outcome": outcome, "reason": reason }))
            .collect();
        Ok((200, Some(json!({ "results": rs }))))
    }

    #[test]
    fn accepted_and_duplicate_settle_rejected_is_quarantined_not_dropped() {
        let s = store_with(3);
        let t = Fake::new(vec![receipt(vec![
            ("e0", "accepted", None),
            ("e1", "duplicate", None),
            ("e2", "rejected", Some("UNKNOWN_CAMERA")),
        ])]);
        let step = Syncer::new(&s, &t, 100).step();
        assert_eq!(step, Step::Progress { delivered: 2, quarantined: 1 });
        let c = s.counts().unwrap();
        assert_eq!((c.pending, c.delivered, c.quarantined), (0, 2, 1));
    }

    #[test]
    fn failures_never_lose_events() {
        for reply in [
            Err("Io".to_string()),
            Ok((500, None)),
            Ok((503, None)),
            Ok((429, None)),
            Ok((401, None)),
            Ok((200, None)),
            Ok((200, Some(json!({ "oops": 1 })))),
        ] {
            let s = store_with(2);
            let t = Fake::new(vec![reply]);
            assert!(matches!(Syncer::new(&s, &t, 100).step(), Step::Retry(_)));
            assert_eq!(s.counts().unwrap().pending, 2);
        }
    }

    #[test]
    fn events_missing_from_the_receipt_stay_pending() {
        let s = store_with(2);
        let t = Fake::new(vec![receipt(vec![("e0", "accepted", None)])]);
        Syncer::new(&s, &t, 100).step();
        let c = s.counts().unwrap();
        assert_eq!((c.pending, c.delivered), (1, 1));
    }

    #[test]
    fn oversized_batches_are_halved_down_to_one_then_quarantined() {
        let s = store_with(4);
        let t = Fake::new(vec![
            Ok((413, None)),
            Ok((413, None)),
            Ok((413, None)),
            Ok((422, None)),
        ]);
        let mut sync = Syncer::new(&s, &t, 100);
        assert_eq!(sync.step(), Step::Retry(Duration::ZERO)); // 4 -> 2
        assert_eq!(sync.step(), Step::Retry(Duration::ZERO)); // 2 -> 1
        assert_eq!(sync.step(), Step::Progress { delivered: 0, quarantined: 1 }); // single event
        assert_eq!(*t.1.borrow(), vec![4, 2, 1]);
        assert_eq!(s.counts().unwrap().quarantined, 1);
        assert_eq!(s.counts().unwrap().pending, 3);
    }

    #[test]
    fn backoff_grows_then_resets_after_success() {
        let s = store_with(1);
        let t = Fake::new(vec![Err("Io".into()), Err("Io".into()), Err("Io".into())]);
        let mut sync = Syncer::new(&s, &t, 100);
        let waits: Vec<_> = (0..3).map(|_| sync.step()).collect();
        assert_eq!(
            waits,
            [Step::Retry(Duration::from_secs(1)), Step::Retry(Duration::from_secs(2)), Step::Retry(Duration::from_secs(4))]
        );
        let t = Fake::new(vec![receipt(vec![("e0", "accepted", None)]), Err("Io".into())]);
        let mut sync = Syncer::new(&s, &t, 100);
        sync.step();
        s.append("e9", &json!({"event_id":"e9"}).to_string()).unwrap();
        assert_eq!(sync.step(), Step::Retry(Duration::from_secs(1)));
    }

    #[test]
    fn idle_when_nothing_is_pending() {
        let s = store_with(0);
        let t = Fake::new(vec![]);
        assert_eq!(Syncer::new(&s, &t, 100).step(), Step::Idle);
    }
}
