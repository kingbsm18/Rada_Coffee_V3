//! Edge identity and Cloud connection settings, read from the environment.

use std::env;
use std::fmt;
use uuid::Uuid;

pub const MAX_BATCH: usize = 500; // PROPOSED Cloud limit (P27/TD30)

#[derive(Clone)]
pub struct Identity {
    pub tenant_id: Uuid,
    pub establishment_id: Uuid,
    pub box_id: Uuid,
}

#[derive(Clone)]
pub struct Config {
    pub cloud_url: String,
    pub device_token: String,
    pub db_path: String,
    pub identity: Identity,
    pub batch_size: usize,
}

// The token must never reach logs, so Debug is written by hand.
impl fmt::Debug for Config {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Config")
            .field("cloud_url", &self.cloud_url)
            .field("device_token", &"<redacted>")
            .field("db_path", &self.db_path)
            .field("batch_size", &self.batch_size)
            .finish()
    }
}

fn required(name: &str) -> Result<String, String> {
    match env::var(name) {
        Ok(v) if !v.trim().is_empty() => Ok(v.trim().to_string()),
        _ => Err(format!("{name} is required")),
    }
}

fn uuid(name: &str) -> Result<Uuid, String> {
    Uuid::parse_str(&required(name)?).map_err(|_| format!("{name} must be a UUID"))
}

impl Config {
    pub fn from_env() -> Result<Config, String> {
        let cloud_url = required("RADA_EDGE_CLOUD_URL")?.trim_end_matches('/').to_string();
        let insecure = env::var("RADA_EDGE_ALLOW_INSECURE").as_deref() == Ok("1");
        if !(cloud_url.starts_with("https://") || (insecure && cloud_url.starts_with("http://"))) {
            return Err("RADA_EDGE_CLOUD_URL must be https:// (set RADA_EDGE_ALLOW_INSECURE=1 only for local tests)".into());
        }
        let batch_size = match env::var("RADA_EDGE_BATCH_SIZE") {
            Ok(v) => v.parse::<usize>().map_err(|_| "RADA_EDGE_BATCH_SIZE must be a number")?,
            Err(_) => 100,
        };
        if !(1..=MAX_BATCH).contains(&batch_size) {
            return Err(format!("RADA_EDGE_BATCH_SIZE must be between 1 and {MAX_BATCH}"));
        }
        Ok(Config {
            cloud_url,
            device_token: required("RADA_EDGE_DEVICE_TOKEN")?,
            db_path: env::var("RADA_EDGE_DB_PATH").unwrap_or_else(|_| "rada-edge.sqlite".into()),
            identity: Identity {
                tenant_id: uuid("RADA_EDGE_TENANT_ID")?,
                establishment_id: uuid("RADA_EDGE_ESTABLISHMENT_ID")?,
                box_id: uuid("RADA_EDGE_BOX_ID")?,
            },
            batch_size,
        })
    }
}
