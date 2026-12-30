//! Durable local event queue (SQLite). `append` is the durability boundary: once it returns,
//! the event survives a crash or power loss. Events are only ever marked, never silently
//! deleted; retention of delivered events is UNRESOLVED in the spec, so none is purged.

use rusqlite::{params, Connection};
use std::sync::Mutex;

pub struct Pending {
    pub event_id: String,
    pub payload: String,
}

#[derive(Debug, PartialEq, Eq)]
pub struct Counts {
    pub pending: i64,
    pub delivered: i64,
    pub quarantined: i64,
}

pub struct Store {
    conn: Mutex<Connection>,
}

impl Store {
    pub fn open(path: &str) -> rusqlite::Result<Store> {
        let conn = Connection::open(path)?;
        conn.execute_batch(
            "PRAGMA journal_mode = WAL;
             PRAGMA synchronous = FULL;
             CREATE TABLE IF NOT EXISTS events (
                 seq INTEGER PRIMARY KEY AUTOINCREMENT,
                 event_id TEXT NOT NULL UNIQUE,
                 payload TEXT NOT NULL,
                 state TEXT NOT NULL DEFAULT 'pending'
                     CHECK (state IN ('pending', 'delivered', 'quarantined')),
                 reason TEXT,
                 created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
                 settled_at TEXT
             );
             CREATE INDEX IF NOT EXISTS events_pending ON events (state, seq);",
        )?;
        Ok(Store { conn: Mutex::new(conn) })
    }

    pub fn append(&self, event_id: &str, payload: &str) -> rusqlite::Result<()> {
        let conn = self.conn.lock().unwrap();
        conn.execute("INSERT INTO events (event_id, payload) VALUES (?1, ?2)", params![event_id, payload])?;
        Ok(())
    }

    /// Oldest pending events first, so uploads preserve detection order.
    pub fn pending(&self, limit: usize) -> rusqlite::Result<Vec<Pending>> {
        let conn = self.conn.lock().unwrap();
        let mut stmt = conn.prepare(
            "SELECT event_id, payload FROM events WHERE state = 'pending' ORDER BY seq LIMIT ?1",
        )?;
        let rows = stmt.query_map(params![limit as i64], |r| {
            Ok(Pending { event_id: r.get(0)?, payload: r.get(1)? })
        })?;
        rows.collect()
    }

    /// Marks events in one transaction. Idempotent: only pending events change.
    pub fn settle(&self, event_ids: &[String], state: &str, reason: Option<&str>) -> rusqlite::Result<()> {
        debug_assert!(state == "delivered" || state == "quarantined");
        let mut conn = self.conn.lock().unwrap();
        let tx = conn.transaction()?;
        for id in event_ids {
            tx.execute(
                "UPDATE events SET state = ?1, reason = ?2, settled_at = strftime('%Y-%m-%dT%H:%M:%fZ','now')
                 WHERE event_id = ?3 AND state = 'pending'",
                params![state, reason, id],
            )?;
        }
        tx.commit()
    }

    pub fn counts(&self) -> rusqlite::Result<Counts> {
        let conn = self.conn.lock().unwrap();
        let count = |state: &str| -> rusqlite::Result<i64> {
            conn.query_row("SELECT count(*) FROM events WHERE state = ?1", params![state], |r| r.get(0))
        };
        Ok(Counts { pending: count("pending")?, delivered: count("delivered")?, quarantined: count("quarantined")? })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn temp(name: &str) -> String {
        let dir = std::env::temp_dir().join(format!("rada-edge-{}-{}", name, uuid::Uuid::new_v4()));
        std::fs::create_dir_all(&dir).unwrap();
        dir.join("q.sqlite").to_string_lossy().into_owned()
    }

    #[test]
    fn appended_events_survive_reopen_in_order() {
        let path = temp("reopen");
        {
            let s = Store::open(&path).unwrap();
            for i in 0..3 {
                s.append(&format!("e{i}"), &format!("{{\"n\":{i}}}")).unwrap();
            }
        } // dropped without any shutdown step, like a crash
        let s = Store::open(&path).unwrap();
        let ids: Vec<_> = s.pending(10).unwrap().into_iter().map(|p| p.event_id).collect();
        assert_eq!(ids, ["e0", "e1", "e2"]);
    }

    #[test]
    fn settling_is_idempotent_and_never_deletes() {
        let s = Store::open(&temp("settle")).unwrap();
        s.append("a", "{}").unwrap();
        s.append("b", "{}").unwrap();
        s.settle(&["a".into()], "delivered", None).unwrap();
        s.settle(&["a".into()], "quarantined", Some("late")).unwrap(); // no effect on settled rows
        s.settle(&["b".into()], "quarantined", Some("rejected")).unwrap();
        assert_eq!(s.counts().unwrap(), Counts { pending: 0, delivered: 1, quarantined: 1 });
    }

    #[test]
    fn duplicate_event_ids_cannot_be_queued_twice() {
        let s = Store::open(&temp("dup")).unwrap();
        s.append("a", "{}").unwrap();
        assert!(s.append("a", "{}").is_err());
        assert_eq!(s.counts().unwrap().pending, 1);
    }

    #[test]
    fn pending_respects_the_limit() {
        let s = Store::open(&temp("limit")).unwrap();
        for i in 0..5 {
            s.append(&format!("e{i}"), "{}").unwrap();
        }
        assert_eq!(s.pending(2).unwrap().len(), 2);
    }
}
