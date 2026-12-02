//! permcheck.rs — детектор стены разрешений (стадия 4).
//! Боевой урок c12-40: пробуждённый читает письма, но ответить
//! не может без Write-правила. Бинарь проверяет при старте.

use std::path::PathBuf;

pub enum PermState {
    Ok,
    Missing(String),
    Unknown,
}

pub fn check() -> PermState {
    let appdata = match std::env::var("APPDATA") {
        Ok(a) => a,
        Err(_) => return PermState::Unknown,
    };
    let fwd: String = appdata.chars().map(|c| if c as u32 == 92 { char::from_u32(47).unwrap() } else { c }).collect();
    let cfg_path = PathBuf::from(format!(r"{appdata}\devin\config.json"));
    match std::fs::read_to_string(&cfg_path) {
        Ok(s) => {
            if s.contains("devin-avatar/**") {
                PermState::Ok
            } else {
                PermState::Missing(format!("Write({fwd}/devin-avatar/**)"))
            }
        }
        Err(_) => PermState::Unknown,
    }
}
