//! models.rs — список моделей из самого CLI, не хардкод.
//! `devin models` — источник истины: 56 семейств, точные
//! идентификаторы с маркерами версий. Кеш в models.txt рядом
//! с настройками: старт мгновенный, кнопка «обновить» в
//! настройках переспрашивает CLI в фоне.

use std::path::PathBuf;

fn cache_path() -> PathBuf {
    PathBuf::from(std::env::var("APPDATA").unwrap_or_default())
        .join("devin-avatar").join("models.txt")
}

/// (id, короткая подпись) — id уходит в --model, подпись в список
pub fn load_cached() -> Vec<(String, String)> {
    let mut out = Vec::new();
    if let Ok(text) = std::fs::read_to_string(cache_path()) {
        for line in text.lines() {
            if let Some((id, label)) = line.split_once('|') {
                out.push((id.to_string(), label.to_string()));
            }
        }
    }
    out
}

/// опросить CLI и переписать кеш; возвращает число моделей
pub fn refresh(cli: &std::path::Path) -> usize {
    let output = std::process::Command::new(cli)
        .arg("models")
        .output();
    let output = match output {
        Ok(o) => o,
        Err(_) => return 0,
    };
    let text = String::from_utf8_lossy(&output.stdout);
    let mut lines_out = Vec::new();
    for line in text.lines() {
        // строки моделей: отступ в два пробела, id — первый токен
        if !line.starts_with("  ") || line.starts_with("   aliases") {
            continue;
        }
        let trimmed = line.trim();
        if trimmed.starts_with("aliases:") {
            continue;
        }
        let mut parts = trimmed.splitn(2, char::is_whitespace);
        let id = match parts.next() {
            Some(s) if !s.is_empty() => s,
            _ => continue,
        };
        let rest = parts.next().unwrap_or("").trim().to_string();
        // подпись: имя + метка цены. free — важно для выбора,
        // подписываем честно: [free] или стоимость входа
        let name = rest.split('[').next().unwrap_or("").trim().to_string();
        let name = if name.is_empty() { id.to_string() } else { name };
        let price_tag = if rest.contains("Free]") {
            " · free".to_string()
        } else if let Some(i) = rest.find('$') {
            let tail = &rest[i..];
            let end = tail.find('/').map(|j| j + 1).unwrap_or(6);
            format!(" · {}", &tail[..end.min(tail.len())].trim_end())
        } else {
            String::new()
        };
        lines_out.push(format!("{id}|{name}{price_tag}"));
    }
    if !lines_out.is_empty() {
        std::fs::write(cache_path(), lines_out.join("\n")).ok();
    }
    lines_out.len()
}
