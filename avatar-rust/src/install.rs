//! install.rs — установка и удаление (стадия 4).
//! Боевой урок c12-40: пробуждённый читает письма, но без Write-правила
//! на дом аватара ответить не может — print-mode рубит неразрешённое.
//! Установщик сам дописывает правило в %APPDATA%\devin\config.json
//! (с бэкапом) и помнит, что дописал: удаление снимает только своё.

use serde_json::{Value, json};
use std::path::PathBuf;

fn devin_config() -> PathBuf {
    PathBuf::from(std::env::var("APPDATA").unwrap_or_default())
        .join("devin").join("config.json")
}

/// список правил, дописанных установщиком (по строке на правило)
fn ledger() -> PathBuf {
    crate::settings::home().join("installed_rules.txt")
}

fn fwd(p: &std::path::Path) -> String {
    p.to_string_lossy().replace('\\', "/")
}

/// правила, без которых пробуждение глухое
pub fn required_rules() -> Vec<String> {
    vec![format!("Write({}/**)", fwd(&crate::settings::home()))]
}

fn read_config() -> Result<Value, String> {
    let path = devin_config();
    let text = std::fs::read_to_string(&path)
        .map_err(|e| format!("{} не читается ({e}) — запусти devin и войди хотя бы раз", path.display()))?;
    serde_json::from_str(&text).map_err(|e| format!("{} — не JSON: {e}", path.display()))
}

fn allow_list(cfg: &Value) -> Vec<String> {
    cfg.pointer("/permissions/allow")
        .and_then(|a| a.as_array())
        .map(|a| a.iter().filter_map(|v| v.as_str().map(String::from)).collect())
        .unwrap_or_default()
}

fn write_config(cfg: &Value) -> Result<(), String> {
    let path = devin_config();
    let bak = path.with_extension("json.bak-avatar-install");
    std::fs::copy(&path, &bak).map_err(|e| format!("бэкап {} не удался: {e}", bak.display()))?;
    let text = serde_json::to_string_pretty(cfg).map_err(|e| e.to_string())?;
    std::fs::write(&path, text + "\n").map_err(|e| format!("запись {} не удалась: {e}", path.display()))
}

pub enum PermState {
    Ok,
    Missing(Vec<String>),
    Unknown(String),
}

pub fn check() -> PermState {
    match read_config() {
        Err(e) => PermState::Unknown(e),
        Ok(cfg) => {
            let have = allow_list(&cfg);
            let missing: Vec<String> = required_rules().into_iter()
                .filter(|r| !have.contains(r)).collect();
            if missing.is_empty() { PermState::Ok } else { PermState::Missing(missing) }
        }
    }
}

/// дописать недостающие правила; возвращает то, что дописано
pub fn install_permissions() -> Result<Vec<String>, String> {
    let mut cfg = read_config()?;
    let have = allow_list(&cfg);
    let added: Vec<String> = required_rules().into_iter().filter(|r| !have.contains(r)).collect();
    if added.is_empty() {
        crate::log::log("install: разрешения уже на месте");
        return Ok(added);
    }
    let obj = cfg.as_object_mut().ok_or("config.json: корень не объект")?;
    let perms = obj.entry("permissions").or_insert_with(|| json!({}));
    let perms = perms.as_object_mut().ok_or("config.json: permissions не объект")?;
    let allow = perms.entry("allow").or_insert_with(|| json!([]));
    let allow = allow.as_array_mut().ok_or("config.json: permissions.allow не массив")?;
    for r in &added {
        allow.push(json!(r));
    }
    write_config(&cfg)?;
    let mut led = std::fs::read_to_string(ledger()).unwrap_or_default();
    for r in &added {
        led.push_str(r);
        led.push('\n');
    }
    std::fs::create_dir_all(crate::settings::home()).ok();
    std::fs::write(ledger(), led).ok();
    crate::log::log(&format!("install: дописаны правила {added:?}"));
    Ok(added)
}

/// снять только свои правила (по реестру installed_rules.txt)
fn remove_permissions() -> Result<Vec<String>, String> {
    let ours: Vec<String> = std::fs::read_to_string(ledger()).unwrap_or_default()
        .lines().map(|l| l.trim().to_string()).filter(|l| !l.is_empty()).collect();
    if ours.is_empty() {
        return Ok(vec![]);
    }
    let mut cfg = read_config()?;
    let mut removed = Vec::new();
    if let Some(allow) = cfg.pointer_mut("/permissions/allow").and_then(|a| a.as_array_mut()) {
        allow.retain(|v| {
            let hit = v.as_str().map(|s| ours.iter().any(|o| o == s)).unwrap_or(false);
            if hit {
                removed.push(v.as_str().unwrap_or_default().to_string());
            }
            !hit
        });
    }
    if !removed.is_empty() {
        write_config(&cfg)?;
    }
    std::fs::remove_file(ledger()).ok();
    Ok(removed)
}

const RUN_KEY: &str = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run";

/// автозагрузка: Run-ключ реестра (HKCU, без админа)
pub fn autostart(yes: bool) -> bool {
    let ok = if yes {
        match std::env::current_exe() {
            Ok(exe) => std::process::Command::new("reg")
                .args(["add", RUN_KEY, "/v", "DevinAvatar", "/t", "REG_SZ",
                       "/d", &exe.to_string_lossy(), "/f"])
                .output().map(|o| o.status.success()).unwrap_or(false),
            Err(_) => false,
        }
    } else {
        std::process::Command::new("reg")
            .args(["delete", RUN_KEY, "/v", "DevinAvatar", "/f"])
            .output().map(|o| o.status.success()).unwrap_or(false)
    };
    crate::log::log(&format!("autostart {}: {}", if yes { "on" } else { "off" },
                             if ok { "ok" } else { "не вышло/не было" }));
    ok
}

/// удаление: автозагрузка, свои правила; purge — ещё и дом аватара
pub fn uninstall(purge: bool) -> Vec<String> {
    let mut report = Vec::new();
    report.push(if autostart(false) {
        "автозагрузка снята".to_string()
    } else {
        "автозагрузки не было".to_string()
    });
    match remove_permissions() {
        Ok(r) if r.is_empty() => report.push("своих правил в config.json нет".into()),
        Ok(r) => report.push(format!("сняты правила: {}", r.join(", "))),
        Err(e) => report.push(format!("правила не сняты: {e}")),
    }
    crate::log::log(&format!("uninstall (purge={purge}): {report:?}"));
    if purge {
        let home = crate::settings::home();
        match std::fs::remove_dir_all(&home) {
            Ok(_) => report.push(format!("удалён {} (ящик, конфиг, лог)", home.display())),
            Err(e) => report.push(format!("{} не удалён: {e}", home.display())),
        }
    } else {
        report.push(format!("{} оставлен (ящик и переписка); --purge удалит", crate::settings::home().display()));
    }
    report
}
