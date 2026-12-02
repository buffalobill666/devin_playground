//! widget.rs — окно присутствия на egui (стадия 3).
//! Лицо кольцевой твари — painter-примитивы (кольцо + глаза
//! в пустоте), не png: мордочка вида рисуется кодом, масштаб
//! бесплатен. Пузырь из from_devin.txt, статус, ввод -> звонок.
//! Урок tkinter учтён в крови: ввод не может быть вытеснен —
//! egui immediate mode вообще не имеет этой болезни.

use eframe::egui;
use std::fs;
use std::path::PathBuf;

pub struct Avatar {
    pub tray: Option<crate::tray::Tray>,
    pub visible: bool,
    pub ask_autostart: bool,
    mailbox: PathBuf,
    input: String,
    bubble: String,
    status: String,
    blink_until: f64,
    next_blink: f64,
}

impl Avatar {
    pub fn new(mailbox: PathBuf) -> Self {
        let marker = mailbox.join("autostart_decided.txt");
        Avatar {
            tray: None,
            visible: true,
            ask_autostart: !marker.exists(),
            mailbox,
            input: String::new(),
            bubble: String::new(),
            status: "сплю".into(),
            blink_until: 0.0,
            next_blink: 2.0,
        }
    }

    fn read_mailbox(&mut self) {
        if let Ok(s) = fs::read_to_string(self.mailbox.join("from_devin.txt")) {
            let body: String = s.lines().skip(1).collect::<Vec<_>>().join("\n");
            // кап 6 строк + многоточие (SPEC)
            let lines: Vec<&str> = body.lines().collect();
            self.bubble = if lines.len() > 6 {
                format!("{}\n…", lines[..6].join("\n"))
            } else {
                body
            };
        }
        if let Ok(s) = fs::read_to_string(self.mailbox.join("status.txt")) {
            self.status = s.trim().to_string();
        }
    }

    fn ring_color(&self) -> egui::Color32 {
        if self.status.contains("сплю") {
            egui::Color32::from_rgb(60, 80, 110) // спящее кольцо вдвое тусклее
        } else {
            egui::Color32::from_rgb(120, 170, 230)
        }
    }
}

impl eframe::App for Avatar {
    fn ui(&mut self, ui: &mut egui::Ui, _frame: &mut eframe::Frame) {
        let ctx = ui.ctx().clone();
        // события трея
        if let Some(tray) = &self.tray {
            use tray_icon::menu::MenuEvent;
            while let Ok(ev) = MenuEvent::receiver().try_recv() {
                let id = ev.id.0.clone();
                if id == tray.menu_quit {
                    std::process::exit(0);
                } else if id == tray.menu_showhide {
                    self.visible = !self.visible;
                    ctx.send_viewport_cmd(
                        egui::ViewportCommand::Visible(self.visible));
                }
            }
        }
        self.read_mailbox();
        let now = ctx.input(|i| i.time);
        if now > self.next_blink {
            self.blink_until = now + 0.15;
            self.next_blink = now + 2.0 + (now * 7.3) % 4.0; // неровно, урок chime17
        }
        let blinking = now < self.blink_until;
        ctx.request_repaint_after(std::time::Duration::from_millis(200));

        if self.ask_autostart {
            ui.horizontal(|ui| {
                ui.label("вставать в автозагрузку?");
                if ui.button("да").clicked() {
                    autostart_set(true, &self.mailbox);
                    self.ask_autostart = false;
                }
                if ui.button("нет").clicked() {
                    autostart_set(false, &self.mailbox);
                    self.ask_autostart = false;
                }
            });
            ui.separator();
        }
        {
            ui.horizontal(|ui| {
                // лицо: кольцо с глазами в пустоте
                let (rect, _) = ui.allocate_exact_size(
                    egui::vec2(72.0, 72.0), egui::Sense::hover());
                let p = ui.painter();
                let c = rect.center();
                let rc = self.ring_color();
                // кольцо из 24 капель — кольцевая тварь
                for k in 0..24 {
                    let a = k as f32 / 24.0 * std::f32::consts::TAU;
                    let wob = 1.0 + 0.08 * ((k as f32) * 2.7).sin();
                    let pos = c + egui::vec2(a.cos(), a.sin()) * 26.0 * wob;
                    p.circle_filled(pos, 4.2, rc);
                }
                // глаза в пустоте
                let ey = c.y - 4.0;
                for dx in [-9.0, 9.0] {
                    if blinking {
                        p.line_segment(
                            [egui::pos2(c.x + dx - 3.5, ey),
                             egui::pos2(c.x + dx + 3.5, ey)],
                            egui::Stroke::new(1.8, egui::Color32::WHITE),
                        );
                    } else {
                        p.circle_filled(egui::pos2(c.x + dx, ey), 3.2,
                                        egui::Color32::WHITE);
                        p.circle_filled(egui::pos2(c.x + dx + 0.8, ey + 0.5),
                                        1.4, egui::Color32::BLACK);
                    }
                }
                ui.vertical(|ui| {
                    ui.add_space(8.0);
                    ui.label(egui::RichText::new(&self.status)
                        .italics().color(egui::Color32::GRAY));
                });
            });
            ui.separator();
            // пузырь
            egui::ScrollArea::vertical().max_height(150.0).show(ui, |ui| {
                ui.label(&self.bubble);
            });
            ui.separator();
            // ввод — первым думался, первым и стоит; звонок по Enter
            let resp = ui.add(egui::TextEdit::singleline(&mut self.input)
                .hint_text("сказать…"));
            if resp.lost_focus() && ui.input(|i| i.key_pressed(egui::Key::Enter))
                && !self.input.trim().is_empty() {
                let line = format!("{}\n", self.input.trim());
                let path = self.mailbox.join("to_devin.txt");
                use std::io::Write;
                if let Ok(mut f) = fs::OpenOptions::new().create(true).append(true).open(path) {
                    f.write_all(line.as_bytes()).ok();
                }
                self.input.clear();
            }
        }
    }
}

/// автозагрузка через Run-ключ реестра, решение — маркером у ящика
fn autostart_set(yes: bool, mailbox: &std::path::Path) {
    if yes {
        if let Ok(exe) = std::env::current_exe() {
            std::process::Command::new("reg")
                .args(["add", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run",
                       "/v", "DevinAvatar", "/t", "REG_SZ",
                       "/d", &exe.to_string_lossy(), "/f"])
                .output().ok();
        }
    }
    std::fs::write(mailbox.join("autostart_decided.txt"),
                   if yes { "yes" } else { "no" }).ok();
}
