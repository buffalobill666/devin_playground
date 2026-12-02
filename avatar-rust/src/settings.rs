//! settings.rs — настройки аватара: режим агента и модель.
//! Формат файла key=value — читаем глазом, правим рукой,
//! никаких зависимостей. Живёт рядом с почтовым ящиком.

use std::path::PathBuf;

#[derive(Clone, PartialEq)]
pub enum Mode {
    Local,
    Cloud,
}

pub struct Settings {
    pub mode: Mode,
    pub model: String, // пусто = дефолт CLI
    pub free_only: bool,
}

pub const MODELS: &[&str] = &[
    "",        // дефолт CLI
    "swe",     // быстрая и дешёвая — для писем хватает
    "gpt",
    "opus",
    "sonnet",
    "codex",
    "gemini",
];

fn path() -> PathBuf {
    PathBuf::from(std::env::var("APPDATA").unwrap_or_default())
        .join("devin-avatar").join("settings.txt")
}

impl Settings {
    pub fn load() -> Self {
        let mut s = Settings { mode: Mode::Local, model: String::new(), free_only: false };
        if let Ok(text) = std::fs::read_to_string(path()) {
            for line in text.lines() {
                if let Some((k, v)) = line.split_once('=') {
                    match k.trim() {
                        "mode" => {
                            s.mode = if v.trim() == "cloud" { Mode::Cloud } else { Mode::Local };
                        }
                        "model" => s.model = v.trim().to_string(),
                        "free_only" => s.free_only = v.trim() == "1",
                        _ => {}
                    }
                }
            }
        }
        s
    }

    pub fn save(&self) {
        let mode = if self.mode == Mode::Cloud { "cloud" } else { "local" };
        let text = format!("mode={mode}\nmodel={}\n", self.model);
        std::fs::write(path(), text).ok();
    }

    /// аргументы вызова devin для пробуждения
    pub fn wake_args(&self) -> Vec<String> {
        let mut args = Vec::new();
        if self.mode == Mode::Cloud {
            args.push("--cloud".to_string());
        }
        args.push("-p".to_string());
        if !self.model.is_empty() && self.mode == Mode::Local {
            args.push("--model".to_string());
            args.push(self.model.clone());
        }
        args
    }
}
