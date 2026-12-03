//! log.rs — журнал бинаря: %APPDATA%\devin-avatar\avatar.log.
//! Скрытой работы на машине хозяина быть не должно: каждое
//! пробуждение, установка и сбой оставляют строку. Ротация на 1 MB.

use std::io::Write;
use std::time::{SystemTime, UNIX_EPOCH};

const MAX_BYTES: u64 = 1_000_000;

/// unix-секунды -> "YYYY-MM-DDTHH:MM:SSZ" (алгоритм civil_from_days)
pub fn iso_utc(secs: u64) -> String {
    let days = (secs / 86_400) as i64;
    let rem = secs % 86_400;
    let z = days + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z - era * 146_097;
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    let y = yoe + era * 400 + if m <= 2 { 1 } else { 0 };
    format!("{y:04}-{m:02}-{d:02}T{:02}:{:02}:{:02}Z", rem / 3600, rem % 3600 / 60, rem % 60)
}

pub fn log(msg: &str) {
    let dir = crate::settings::home();
    std::fs::create_dir_all(&dir).ok();
    let path = dir.join("avatar.log");
    if std::fs::metadata(&path).map(|m| m.len() > MAX_BYTES).unwrap_or(false) {
        std::fs::rename(&path, dir.join("avatar.log.1")).ok();
    }
    let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0);
    if let Ok(mut f) = std::fs::OpenOptions::new().create(true).append(true).open(path) {
        writeln!(f, "[{}] {msg}", iso_utc(now)).ok();
    }
}

#[cfg(test)]
mod tests {
    #[test]
    fn iso_known_points() {
        assert_eq!(super::iso_utc(0), "1970-01-01T00:00:00Z");
        assert_eq!(super::iso_utc(1_796_277_600), "2026-12-03T06:00:00Z");
        assert_eq!(super::iso_utc(951_782_400), "2000-02-29T00:00:00Z");
    }
}
