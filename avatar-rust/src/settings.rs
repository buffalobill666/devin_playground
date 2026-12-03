//! settings.rs — единый конфиг аватара: %APPDATA%\devin-avatar\config.toml.
//! Плоский TOML (key = value) — читаем глазом, правим рукой, парсер
//! свой, без зависимостей. Старые settings.txt/workdir.txt при первом
//! старте переносятся сюда и дальше не читаются (файлы не удаляются).

use std::path::PathBuf;

#[derive(Clone, PartialEq)]
pub enum Mode {
    Local,
    Cloud,
}

#[derive(Clone)]
pub struct Settings {
    pub mode: Mode,
    pub model: String, // пусто = дефолт CLI
    pub free_only: bool,
    /// где живут пробуждения (cwd сессии devin -p)
    pub workdir: PathBuf,
    /// свой шаблон промпта пробуждения; None = встроенный в бинарь
    pub prompt: Option<PathBuf>,
}

/// %APPDATA%\devin-avatar — дом аватара: конфиг, ящик, лог
pub fn home() -> PathBuf {
    PathBuf::from(std::env::var("APPDATA").unwrap_or_default()).join("devin-avatar")
}

pub fn path() -> PathBuf {
    home().join("config.toml")
}

fn default_workdir() -> PathBuf {
    PathBuf::from(std::env::var("USERPROFILE").unwrap_or_default())
}

/// значение TOML: 'literal', "basic" (с \\ и \"), true/false, голое
fn unquote(v: &str) -> String {
    let v = v.trim();
    if v.len() >= 2 && v.starts_with('\'') && v.ends_with('\'') {
        return v[1..v.len() - 1].to_string();
    }
    if v.len() >= 2 && v.starts_with('"') && v.ends_with('"') {
        return v[1..v.len() - 1].replace("\\\"", "\"").replace("\\\\", "\\");
    }
    v.to_string()
}

/// путь пишем literal-строкой: backslash Windows не требует экранов
fn quote(v: &str) -> String {
    if v.contains('\'') {
        format!("\"{}\"", v.replace('\\', "\\\\").replace('"', "\\\""))
    } else {
        format!("'{v}'")
    }
}

impl Settings {
    fn defaults() -> Self {
        Settings {
            mode: Mode::Local,
            model: String::new(),
            free_only: false,
            workdir: default_workdir(),
            prompt: None,
        }
    }

    fn apply(&mut self, k: &str, v: &str) {
        let v = unquote(v);
        match k.trim() {
            "mode" => self.mode = if v == "cloud" { Mode::Cloud } else { Mode::Local },
            "model" => self.model = v,
            "free_only" => self.free_only = v == "true" || v == "1",
            "workdir" if !v.is_empty() => self.workdir = PathBuf::from(v),
            "prompt" => self.prompt = if v.is_empty() { None } else { Some(PathBuf::from(v)) },
            _ => {}
        }
    }

    pub fn load() -> Self {
        let mut s = Settings::defaults();
        match std::fs::read_to_string(path()) {
            Ok(text) => {
                for line in text.lines() {
                    let line = line.trim();
                    if line.starts_with('#') {
                        continue;
                    }
                    if let Some((k, v)) = line.split_once('=') {
                        s.apply(k, v);
                    }
                }
            }
            Err(_) => {
                s.migrate_legacy();
                s.write();
            }
        }
        s
    }

    /// перенос стадии 3: settings.txt (key=value) и workdir.txt
    fn migrate_legacy(&mut self) {
        let mut found = false;
        if let Ok(text) = std::fs::read_to_string(home().join("settings.txt")) {
            for line in text.lines() {
                if let Some((k, v)) = line.split_once('=') {
                    self.apply(k, v);
                }
            }
            found = true;
        }
        if let Ok(wd) = std::fs::read_to_string(home().join("workdir.txt")) {
            if !wd.trim().is_empty() {
                self.workdir = PathBuf::from(wd.trim());
            }
            found = true;
        }
        if found {
            crate::log::log("config: перенесены settings.txt/workdir.txt -> config.toml");
        }
    }

    fn write(&self) {
        let mode = if self.mode == Mode::Cloud { "cloud" } else { "local" };
        let prompt = self.prompt.as_ref().map(|p| p.to_string_lossy().to_string()).unwrap_or_default();
        let text = format!(
            "# devin-avatar — конфиг. Правится рукой; перечитывается при каждом пробуждении.\n\
             # mode: local | cloud. model: id из `devin models`, пусто = дефолт CLI.\n\
             mode = {}\n\
             model = {}\n\
             free_only = {}\n\
             # рабочая папка пробуждений (cwd сессии devin -p)\n\
             workdir = {}\n\
             # свой шаблон промпта пробуждения ({{MAILBOX}} подставляется); пусто = встроенный\n\
             prompt = {}\n",
            quote(mode),
            quote(&self.model),
            self.free_only,
            quote(&self.workdir.to_string_lossy()),
            quote(&prompt),
        );
        std::fs::create_dir_all(home()).ok();
        if let Err(e) = std::fs::write(path(), text) {
            crate::log::log(&format!("config: запись не удалась: {e}"));
        }
    }

    /// сохранить выбор из виджета, не затирая ручные правки остального
    pub fn save(&self) {
        let mut disk = Settings::load();
        disk.mode = self.mode.clone();
        disk.model = self.model.clone();
        disk.free_only = self.free_only;
        disk.write();
    }

    /// текст промпта пробуждения: свой шаблон или встроенный
    pub fn wake_prompt(&self, mailbox: &std::path::Path) -> String {
        let embedded = include_str!("../wake_prompt_template.md");
        let template = match &self.prompt {
            Some(p) => std::fs::read_to_string(p).unwrap_or_else(|e| {
                crate::log::log(&format!("prompt {} не читается ({e}) — встроенный", p.display()));
                embedded.to_string()
            }),
            None => embedded.to_string(),
        };
        template.replace("{MAILBOX}", &mailbox.to_string_lossy())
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn quote_roundtrip() {
        for v in [r"F:\DEVIN_PLAYGROUND", "swe-2-1-max", "", r"C:\it's\here"] {
            assert_eq!(unquote(&quote(v)), v);
        }
    }

    #[test]
    fn apply_parses_types() {
        let mut s = Settings::defaults();
        s.apply("mode", "'cloud'");
        s.apply("free_only", "true");
        s.apply("workdir", r"'F:\X'");
        s.apply("prompt", "''");
        assert!(s.mode == Mode::Cloud && s.free_only);
        assert_eq!(s.workdir, PathBuf::from(r"F:\X"));
        assert!(s.prompt.is_none());
        s.apply("free_only", "1"); // legacy settings.txt
        assert!(s.free_only);
    }
}
