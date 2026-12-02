//! devin-avatar — присутствие прерывного агента.
//! Стадия 1: детект CLI. Нет CLI — вежливое сообщение и выход.

mod appearance;
mod models;
mod permcheck;
mod settings;
mod scheduler;
mod tray;
mod widget;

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
                let mailbox = std::path::PathBuf::from(
                    std::env::var("APPDATA").unwrap_or_default())
                    .join("devin-avatar").join("mailbox");
                std::fs::create_dir_all(&mailbox).ok();
                if let permcheck::PermState::Missing(need) = permcheck::check() {
                    let warn = format!("init
Аватар не сможет отвечать: добавь
{need}
в devin/config.json — permissions.allow");
                    std::fs::write(mailbox.join("from_devin.txt"), warn).ok();
                }
                // живой цикл: поток планировщика, 20с опрос
                let cli_bg = cli.clone();
                let mb_bg = mailbox.clone();
                std::thread::spawn(move || {
                    let mb = scheduler::Mailbox::new(mb_bg);
                    let mut deb = scheduler::Debounce::new();
                    let cfgp = std::path::PathBuf::from(
                        std::env::var("APPDATA").unwrap_or_default())
                        .join("devin-avatar").join("workdir.txt");
                    let wd = std::fs::read_to_string(&cfgp)
                        .map(|s| std::path::PathBuf::from(s.trim().to_string()))
                        .unwrap_or_else(|_| std::path::PathBuf::from(
                            std::env::var("USERPROFILE").unwrap_or_default()));
                    let pf = wd.join("avatar").join("wake_prompt.md");
                    loop {
                        let sig = mb.signal();
                        let fire = match sig {
                            scheduler::Signal::None => false,
                            _ => deb.allow(&sig),
                        };
                        if fire {
                            let st = settings::Settings::load();
                            scheduler::wake(&cli_bg, &mb, &wd, &pf, &st);
                        }
                        std::thread::sleep(std::time::Duration::from_secs(20));
                    }
                });
                let opts = eframe::NativeOptions {
                    viewport: eframe::egui::ViewportBuilder::default()
                        .with_inner_size([310.0, 400.0])
                        .with_decorations(false)
                        .with_transparent(true)
                        .with_always_on_top(),
                    ..Default::default()
                };
                let tray = tray::build();
                eframe::run_native("devin-avatar", opts, Box::new(move |_cc| {
                    let mut av = widget::Avatar::new(mailbox, cli.clone());
                    av.tray = tray;
                    Ok(Box::new(av))
                })).ok();
            } else {
                println!("аутентификация: credentials.toml НЕ найден —");
                println!("сначала запустите devin и войдите, я подожду во сне.");
            }
        }
    }
}
