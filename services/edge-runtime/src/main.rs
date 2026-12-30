//! rada-edge: durable CV event intake and Cloud sync.
//!
//! Usage:
//!   detector | rada-edge run [--exit-when-drained] [--drain-timeout SECONDS]
//!   rada-edge status
//!
//! The detector (any process, any model) prints one JSON detection per line on stdout.
//! This binary validates it, stamps identity, queues it durably and uploads it.

mod config;
mod intake;
mod store;
mod sync;

use config::Config;
use std::io::BufRead;
use std::process::ExitCode;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::Arc;
use std::thread;
use std::time::{Duration, Instant};
use store::Store;
use sync::{Step, Syncer, UreqTransport};

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let config = match Config::from_env() {
        Ok(c) => c,
        Err(e) => {
            eprintln!("configuration error: {e}");
            return ExitCode::from(64);
        }
    };
    let store = match Store::open(&config.db_path) {
        Ok(s) => Arc::new(s),
        Err(e) => {
            eprintln!("cannot open local store: {e}");
            return ExitCode::from(74);
        }
    };
    match args.first().map(String::as_str) {
        Some("status") => {
            match store.counts() {
                Ok(c) => println!(
                    "{{\"pending\":{},\"delivered\":{},\"quarantined\":{}}}",
                    c.pending, c.delivered, c.quarantined
                ),
                Err(e) => {
                    eprintln!("status error: {e}");
                    return ExitCode::from(74);
                }
            }
            ExitCode::SUCCESS
        }
        Some("run") => run(&config, store, &args[1..]),
        _ => {
            eprintln!("usage: rada-edge run [--exit-when-drained] [--drain-timeout SECONDS] | status");
            ExitCode::from(64)
        }
    }
}

fn run(config: &Config, store: Arc<Store>, flags: &[String]) -> ExitCode {
    let exit_when_drained = flags.iter().any(|f| f == "--exit-when-drained");
    let drain_timeout = flags
        .iter()
        .position(|f| f == "--drain-timeout")
        .and_then(|i| flags.get(i + 1))
        .and_then(|v| v.parse::<u64>().ok());

    let input_done = Arc::new(AtomicBool::new(false));
    let rejected_lines = Arc::new(AtomicU64::new(0));
    let reader = {
        let (store, done, rejected, identity) =
            (store.clone(), input_done.clone(), rejected_lines.clone(), config.identity.clone());
        thread::spawn(move || {
            for (number, line) in std::io::stdin().lock().lines().enumerate() {
                let Ok(line) = line else { break };
                if line.trim().is_empty() {
                    continue;
                }
                match intake::build_event(&line, &identity) {
                    Ok(event) => {
                        if let Err(e) = store.append(&event.event_id.to_string(), &event.payload) {
                            eprintln!("intake: could not queue line {}: {e}", number + 1);
                            rejected.fetch_add(1, Ordering::Relaxed);
                        }
                    }
                    Err(reason) => {
                        // Never echo the line itself: it is detector output, not trusted input.
                        eprintln!("intake: line {} rejected: {reason}", number + 1);
                        rejected.fetch_add(1, Ordering::Relaxed);
                    }
                }
            }
            done.store(true, Ordering::SeqCst);
        })
    };

    let transport = UreqTransport::new(&config.cloud_url, &config.device_token);
    let mut syncer = Syncer::new(&store, &transport, config.batch_size);
    let started = Instant::now();
    loop {
        match syncer.step() {
            Step::Progress { .. } => {}
            Step::Retry(wait) => thread::sleep(wait),
            Step::Idle => {
                if exit_when_drained && input_done.load(Ordering::SeqCst) {
                    // Re-check once: a final line may have been queued after the last step.
                    if store.counts().map(|c| c.pending == 0).unwrap_or(false) {
                        break;
                    }
                } else {
                    thread::sleep(Duration::from_millis(300));
                }
            }
        }
        if let Some(limit) = drain_timeout {
            if started.elapsed() > Duration::from_secs(limit) {
                let pending = store.counts().map(|c| c.pending).unwrap_or(-1);
                eprintln!("drain timeout: {pending} events still queued (kept safely on disk)");
                return ExitCode::from(2);
            }
        }
    }
    let _ = reader.join();
    if let Ok(c) = store.counts() {
        println!(
            "{{\"pending\":{},\"delivered\":{},\"quarantined\":{},\"rejected_input_lines\":{}}}",
            c.pending,
            c.delivered,
            c.quarantined,
            rejected_lines.load(Ordering::Relaxed)
        );
    }
    ExitCode::SUCCESS
}
