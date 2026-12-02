//! devin-avatar — присутствие прерывного агента.
//! Стадия 1: детект CLI. Нет CLI — вежливое сообщение и выход.

mod scheduler;

use std::path::PathBuf;
use std::process::Command;

/// Где искать devin CLI, в порядке приоритета.
fn candidates() -> Vec<PathBuf> {
    let mut v = Vec::new();
    // 1. PATH — вдруг пользователь сам положил куда хотел
    if let Ok(output) = Command::new("where").arg("devin").output() {
        let stdout = String::from_utf8_lossy(&output.stdout);
        for line in stdout.lines() {
            let p = PathBuf::from(line.trim());
            if p.exists() {
                v.push(p);
            }
        }
    }
    // 2. стандартный путь Windows
    if let Ok(local) = std::env::var("LOCALAPPDATA") {
        v.push(PathBuf::from(format!(
            r"{local}\devin\cli\bin\devin.exe"
        )));
    }
    // 3. unix-пути (на будущее)
    if let Ok(home) = std::env::var("HOME") {
        v.push(PathBuf::from(format!("{home}/.local/bin/devin")));
        v.push(PathBuf::from(format!(
            "{home}/.local/share/devin/cli/bin/devin"
        )));
    }
    v
}

fn check_auth() -> bool {
    if let Ok(appdata) = std::env::var("APPDATA") {
        let creds = PathBuf::from(format!(r"{appdata}\devin\credentials.toml"));
        return creds.exists();
    }
    false
}

fn main() {
    println!("devin-avatar: ищу CLI...");
    let found: Vec<PathBuf> = candidates().into_iter().filter(|p| p.exists()).collect();
    match found.first() {
        None => {
            println!("Devin CLI не найден на этой машине.");
            println!("Аватару нужен CLI: https://devin.ai — после установки");
            println!("вернитесь, я проснусь здесь же.");
            std::process::exit(1);
        }
        Some(cli) => {
            println!("CLI найден: {}", cli.display());
            // версия — первый контакт
            match Command::new(cli).arg("--version").output() {
                Ok(out) => println!("версия: {}", String::from_utf8_lossy(&out.stdout).trim()),
                Err(e) => println!("не смог спросить версию: {e}"),
            }
            if check_auth() {
                println!("аутентификация: credentials.toml на месте — можно просыпаться");
            } else {
                println!("аутентификация: credentials.toml НЕ найден —");
                println!("сначала запустите devin и войдите, я подожду во сне.");
            }
        }
    }
}
