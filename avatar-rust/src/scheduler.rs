//! scheduler.rs — планировщик пробуждений (SPEC.md, mailbox v1).
//! Опрос почты, звонок/будильник, адаптивный дебаунс, лок с pid.
//! Ничего GUI — живёт в своём потоке, std-only.

use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

pub struct Mailbox {
    pub dir: PathBuf,
}

pub enum Signal {
    Doorbell,
    Alarm,
    None,
}

fn now_unix() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_secs()
}

impl Mailbox {
    pub fn new(dir: PathBuf) -> Self {
        fs::create_dir_all(&dir).ok();
        Mailbox { dir }
    }

    fn file(&self, name: &str) -> PathBuf {
        self.dir.join(name)
    }

    /// Дверной звонок: непустой to_devin.txt
    pub fn doorbell(&self) -> bool {
        fs::read_to_string(self.file("to_devin.txt"))
            .map(|s| !s.trim().is_empty())
            .unwrap_or(false)
    }

    /// Будильник: unix-время наступило
    pub fn alarm_due(&self) -> bool {
        match fs::read_to_string(self.file("wake_policy.txt")) {
            Ok(s) => {
                let s = s.trim();
                if s == "never" || s.is_empty() {
                    return false;
                }
                s.parse::<u64>().map(|t| t <= now_unix()).unwrap_or(false)
            }
            Err(_) => false,
        }
    }

    /// Лок жив, только если pid существует
    pub fn locked(&self) -> bool {
        let lock = self.file("session.lock");
        let pid: u32 = match fs::read_to_string(&lock) {
            Ok(s) => match s.trim().parse() {
                Ok(p) => p,
                Err(_) => return false,
            },
            Err(_) => return false,
        };
        pid_alive(pid)
    }

    pub fn signal(&self) -> Signal {
        if self.locked() {
            return Signal::None;
        }
        if self.doorbell() {
            return Signal::Doorbell;
        }
        if self.alarm_due() {
            return Signal::Alarm;
        }
        Signal::None
    }
}

#[cfg(windows)]
fn pid_alive(pid: u32) -> bool {
    // tasklist фильтром — грубо, зато без crate-зависимостей
    Command::new("tasklist")
        .args(["/FI", &format!("PID eq {pid}"), "/NH"])
        .output()
        .map(|o| {
            let s = String::from_utf8_lossy(&o.stdout);
            s.contains(&pid.to_string()) && !s.contains("No tasks")
        })
        .unwrap_or(false)
}

#[cfg(not(windows))]
fn pid_alive(pid: u32) -> bool {
    Path::new(&format!("/proc/{pid}")).exists()
}

/// Адаптивный дебаунс (SPEC §3): серия — 150с, тишина — 600с.
pub struct Debounce {
    last_wake: u64,
    last_msg: u64,
}

impl Debounce {
    pub fn new() -> Self {
        Debounce { last_wake: 0, last_msg: 0 }
    }

    pub fn allow(&mut self, signal: &Signal) -> bool {
        let now = now_unix();
        let conversation = now - self.last_msg < 300;
        let need = if conversation { 150 } else { 600 };
        if matches!(signal, Signal::Doorbell) {
            self.last_msg = now;
        }
        if now - self.last_wake >= need {
            self.last_wake = now;
            true
        } else {
            false
        }
    }
}

/// Пробуждение: devin -p с промптом, stdout в файл, лок с pid.
pub fn wake(cli: &Path, mailbox: &Mailbox, settings: &crate::settings::Settings) {
    let stamp = chrono_stamp();
    let out_path = mailbox.dir.join(format!("../wakes/wake-{stamp}.out.txt"));
    fs::create_dir_all(out_path.parent().unwrap()).ok();
    let prompt = settings.wake_prompt(&mailbox.dir);
    let out = match fs::File::create(&out_path) {
        Ok(f) => f,
        Err(e) => {
            crate::log::log(&format!("wake: {} не создан: {e}", out_path.display()));
            return;
        }
    };
    let mut cmd = Command::new(cli);
    let mut args = settings.wake_args();
    args.push("--respect-workspace-trust".to_string());
    args.push("false".to_string());
    args.push("--".to_string());
    args.push(prompt);
    cmd.args(&args)
        .current_dir(&settings.workdir)
        .stdout(out.try_clone().unwrap())
        .stderr(out)
        .stdin(std::process::Stdio::null());
    match cmd.spawn() {
        Ok(child) => {
            fs::write(mailbox.file("session.lock"), child.id().to_string()).ok();
            crate::log::log(&format!("wake: pid {} cwd {} args {:?} -> wake-{stamp}.out.txt",
                child.id(), settings.workdir.display(), &args[..args.len() - 1]));
        }
        Err(e) => crate::log::log(&format!("wake: spawn не удался: {e}")),
    }
}

fn chrono_stamp() -> String {
    // без chrono: unix-таймстамп как метка — честно и монотонно
    format!("{}", now_unix())
}
