//! devin-avatar — присутствие прерывного агента.
//! Стадия 1: детект CLI. Нет CLI — вежливое сообщение и выход.

mod appearance;
mod install;
mod log;
mod models;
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

const USAGE: &str = "devin-avatar — присутствие прерывного агента

  devin-avatar                    запуск: окно, трей, планировщик
  devin-avatar --install          дописать разрешения в devin/config.json
  devin-avatar --uninstall        снять автозагрузку и свои разрешения
  devin-avatar --uninstall --purge  то же + удалить %APPDATA%\\devin-avatar
  devin-avatar --help             эта справка";

/// служебные режимы: true = отработали, GUI не поднимать
fn run_flags(args: &[String]) -> bool {
    let has = |f: &str| args.iter().any(|a| a == f);
    if has("--help") || has("-h") {
        println!("{USAGE}");
    } else if has("--install") {
        match install::install_permissions() {
            Ok(added) if added.is_empty() => println!("разрешения уже на месте — ничего не менял"),
            Ok(added) => println!("дописано в devin/config.json: {}", added.join(", ")),
            Err(e) => {
                println!("установка не удалась: {e}");
                std::process::exit(2);
            }
        }
        settings::Settings::load();
        println!("конфиг: {}", settings::path().display());
    } else if has("--uninstall") {
        for line in install::uninstall(has("--purge")) {
            println!("{line}");
        }
    } else if let Some(a) = args.iter().find(|a| a.starts_with('-')) {
        println!("неизвестный флаг {a}\n\n{USAGE}");
        std::process::exit(2);
    } else {
        return false;
    }
    true
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if run_flags(&args) {
        return;
    }
    log::log("старт");
    println!("devin-avatar: ищу CLI...");
    let found: Vec<PathBuf> = candidates().into_iter().filter(|p| p.exists()).collect();
    match found.first() {
        None => {
            log::log("CLI не найден — выход");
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
                log::log(&format!("CLI {}", cli.display()));
                let mailbox = settings::home().join("mailbox");
                std::fs::create_dir_all(&mailbox).ok();
                let perms = install::check();
                match &perms {
                    install::PermState::Ok => log::log("разрешения: на месте"),
                    install::PermState::Missing(m) => log::log(&format!("разрешения: нет {m:?}")),
                    install::PermState::Unknown(e) => log::log(&format!("разрешения: не проверить — {e}")),
                }
                // живой цикл: поток планировщика, 20с опрос;
                // конфиг перечитывается на каждом пробуждении
                let cli_bg = cli.clone();
                let mb_bg = mailbox.clone();
                std::thread::spawn(move || {
                    let mb = scheduler::Mailbox::new(mb_bg);
                    let mut deb = scheduler::Debounce::new();
                    loop {
                        let sig = mb.signal();
                        let fire = match sig {
                            scheduler::Signal::None => false,
                            _ => deb.allow(&sig),
                        };
                        if fire {
                            let kind = if matches!(sig, scheduler::Signal::Doorbell) { "звонок" } else { "будильник" };
                            log::log(&format!("сигнал: {kind}"));
                            let st = settings::Settings::load();
                            scheduler::wake(&cli_bg, &mb, &st);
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
                    av.perms_missing = matches!(perms, install::PermState::Missing(_));
                    av.tray = tray;
                    Ok(Box::new(av))
                })).ok();
            } else {
                log::log("credentials.toml не найден — выход");
                println!("аутентификация: credentials.toml НЕ найден —");
                println!("сначала запустите devin и войдите, я подожду во сне.");
            }
        }
    }
}
