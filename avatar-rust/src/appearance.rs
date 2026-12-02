//! appearance.rs — живой облик: морфология как автобиография.
//! Параметры в appearance.txt (key=value), пробуждённый может
//! переписать их сам — с записью в журнал, почему. Форма есть
//! летопись, которую несёт тело. Читается каждые пару секунд:
//! изменения проявляются на глазах, без перезапуска.

use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

pub struct Appearance {
    pub droplets: u32,   // капель в кольце — осадок пережитого
    pub hue: f32,        // базовый оттенок 0..360
    pub wobble: f32,     // амплитуда дыхания кольца
    pub eye_gap: f32,    // разнос глаз
    pub note: String,    // почему форма такая — строка летописи
    loaded_at: f64,
    mtime: SystemTime,
}

fn path() -> PathBuf {
    PathBuf::from(std::env::var("APPDATA").unwrap_or_default())
        .join("devin-avatar").join("appearance.txt")
}

fn now() -> f64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs_f64()).unwrap_or(0.0)
}

impl Appearance {
    pub fn new() -> Self {
        let mut a = Appearance {
            droplets: 24, hue: 210.0, wobble: 0.08, eye_gap: 9.0,
            note: String::new(), loaded_at: 0.0,
            mtime: UNIX_EPOCH,
        };
        a.reload();
        a
    }

    /// перечитывает не чаще раза в 2 секунды и только если файл изменился
    pub fn reload_maybe(&mut self) {
        if now() - self.loaded_at < 2.0 { return; }
        self.loaded_at = now();
        let mt = std::fs::metadata(path()).and_then(|m| m.modified()).unwrap_or(UNIX_EPOCH);
        if mt != self.mtime {
            self.mtime = mt;
            self.reload();
        }
    }

    fn reload(&mut self) {
        if let Ok(text) = std::fs::read_to_string(path()) {
            for line in text.lines() {
                if let Some((k, v)) = line.split_once('=') {
                    match k.trim() {
                        "droplets" => if let Ok(n) = v.trim().parse() { self.droplets = n },
                        "hue" => if let Ok(x) = v.trim().parse() { self.hue = x },
                        "wobble" => if let Ok(x) = v.trim().parse() { self.wobble = x },
                        "eye_gap" => if let Ok(x) = v.trim().parse() { self.eye_gap = x },
                        "note" => self.note = v.trim().to_string(),
                        _ => {}
                    }
                }
            }
        }
    }
}
