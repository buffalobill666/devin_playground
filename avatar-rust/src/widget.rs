//! widget.rs — свободный виджет на рабочем столе: без рамки,
//! прозрачный фон, перетаскивается за тело. Лицо кольцевой твари
//! рисуется кодом из живого облика (appearance) — форма есть
//! осадок пережитого. Настройки — в самом виджете: режим агента
//! и модель, честно подписанные.

use eframe::egui;
use std::fs;
use std::path::PathBuf;

pub struct Avatar {
    pub tray: Option<crate::tray::Tray>,
    pub visible: bool,
    pub ask_autostart: bool,
    pub perms_missing: bool,
    perms_msg: String,
    mailbox: PathBuf,
    input: String,
    bubble: String,
    status: String,
    blink_until: f64,
    next_blink: f64,
    settings: crate::settings::Settings,
    show_settings: bool,
    appearance: crate::appearance::Appearance,
    cli: PathBuf,
    models: Vec<(String, String)>,
    models_refreshing: bool,
    models_count_msg: String,
}

impl Avatar {
    pub fn new(mailbox: PathBuf, cli: PathBuf) -> Self {
        let marker = mailbox.join("autostart_decided.txt");
        Avatar {
            tray: None,
            visible: true,
            ask_autostart: !marker.exists(),
            perms_missing: false,
            perms_msg: String::new(),
            mailbox,
            input: String::new(),
            bubble: String::new(),
            status: "сплю".into(),
            blink_until: 0.0,
            next_blink: 2.0,
            settings: crate::settings::Settings::load(),
            show_settings: false,
            appearance: crate::appearance::Appearance::new(),
            cli,
            models: crate::models::load_cached(),
            models_refreshing: false,
            models_count_msg: String::new(),
        }
    }

    fn read_mailbox(&mut self) {
        if let Ok(s) = fs::read_to_string(self.mailbox.join("from_devin.txt")) {
            let body: String = s.lines().skip(1).collect::<Vec<_>>().join("\n");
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

    fn ring_color(&self, base_alpha: u8) -> egui::Color32 {
        let (r, g, b) = hue_to_rgb(self.appearance.hue);
        let dim = if self.status.contains("сплю") { 0.5 } else { 1.0 };
        egui::Color32::from_rgba_unmultiplied(
            (r as f32 * dim) as u8,
            (g as f32 * dim) as u8,
            (b as f32 * dim) as u8,
            base_alpha)
    }
}

fn hue_to_rgb(h: f32) -> (u8, u8, u8) {
    let h = h.rem_euclid(360.0) / 60.0;
    let x = 1.0 - (h % 2.0 - 1.0).abs();
    let (r, g, b) = match h as u32 {
        0 => (1.0, x, 0.0),
        1 => (x, 1.0, 0.0),
        2 => (0.0, 1.0, x),
        3 => (0.0, x, 1.0),
        4 => (x, 0.0, 1.0),
        _ => (1.0, 0.0, x),
    };
    ((r * 200.0 + 55.0) as u8, (g * 200.0 + 55.0) as u8, (b * 200.0 + 55.0) as u8)
}

impl eframe::App for Avatar {
    fn ui(&mut self, ui: &mut egui::Ui, frame: &mut eframe::Frame) {
        let ctx = ui.ctx().clone();
        if let Some(tray) = &self.tray {
            use tray_icon::menu::MenuEvent;
            while let Ok(ev) = MenuEvent::receiver().try_recv() {
                let id = ev.id.0.clone();
                if id == tray.menu_quit {
                    std::process::exit(0);
                } else if id == tray.menu_showhide {
                    self.visible = !self.visible;
                    ctx.send_viewport_cmd(egui::ViewportCommand::Visible(self.visible));
                }
            }
        }
        self.read_mailbox();
        self.appearance.reload_maybe();
        let now = ctx.input(|i| i.time);
        if now > self.next_blink {
            self.blink_until = now + 0.15;
            self.next_blink = now + 2.0 + (now * 7.3) % 4.0;
        }
        let blinking = now < self.blink_until;
        ctx.request_repaint_after(std::time::Duration::from_millis(200));

        // вся поверхность — зона перетаскивания (безрамочное окно)
        let drag_resp = ui.interact(ui.max_rect(), ui.id().with("drag"),
                                    egui::Sense::click_and_drag());
        if drag_resp.dragged() {
            ctx.send_viewport_cmd(egui::ViewportCommand::StartDrag);
        }

        // стена разрешений: без Write-правила пробуждённый глух
        if self.perms_missing || !self.perms_msg.is_empty() {
            ui.horizontal(|ui| {
                if self.perms_missing {
                    ui.label("ответить не смогу: нет разрешения");
                    if ui.button("выписать").clicked() {
                        match crate::install::install_permissions() {
                            Ok(_) => {
                                self.perms_missing = false;
                                self.perms_msg = "разрешение выписано".into();
                            }
                            Err(e) => self.perms_msg = e,
                        }
                    }
                } else {
                    ui.label(egui::RichText::new(&self.perms_msg).small());
                    if ui.small_button("ок").clicked() {
                        self.perms_msg.clear();
                    }
                }
            });
            if self.perms_missing && !self.perms_msg.is_empty() {
                ui.label(egui::RichText::new(&self.perms_msg).small().color(egui::Color32::LIGHT_RED));
            }
            ui.separator();
        }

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

        // лицо: кольцо с глазами — по живому облику
        ui.horizontal(|ui| {
            let (rect, _) = ui.allocate_exact_size(
                egui::vec2(84.0, 84.0), egui::Sense::hover());
            let p = ui.painter();
            let c = rect.center();
            let rc = self.ring_color(255);
            let droplets = self.appearance.droplets;
            let wobble = self.appearance.wobble;
            let eye_gap = self.appearance.eye_gap;
            let breathe = 1.0 + 0.03 * (now as f32 * 1.3).sin();
            for k in 0..droplets {
                let a = k as f32 / droplets.max(1) as f32 * std::f32::consts::TAU;
                let wob = 1.0 + wobble * ((k as f32) * 2.7).sin();
                let pos = c + egui::vec2(a.cos(), a.sin()) * 30.0 * wob * breathe;
                p.circle_filled(pos, 4.2, rc);
            }
            let ey = c.y - 4.0;
            for dx in [-eye_gap, eye_gap] {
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
                ui.add_space(10.0);
                ui.label(egui::RichText::new(&self.status)
                    .italics().color(egui::Color32::GRAY));
                if !self.appearance.note.is_empty() {
                    ui.label(egui::RichText::new(&self.appearance.note)
                        .small().color(egui::Color32::DARK_GRAY));
                }
            });
        });
        ui.separator();

        // пузырь
        egui::ScrollArea::vertical().max_height(130.0).show(ui, |ui| {
            ui.label(&self.bubble);
        });
        ui.separator();

        // ввод — звонок по Enter
        ui.horizontal(|ui| {
            let resp = ui.add(egui::TextEdit::singleline(&mut self.input)
                .hint_text("сказать…").desired_width(200.0));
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
            if ui.button("⚙").clicked() {
                self.show_settings = !self.show_settings;
            }
        });

        // настройки — честно подписанные
        if self.show_settings {
            ui.separator();
            ui.label(egui::RichText::new("режим агента").strong());
            let mut changed = false;
            if ui.radio_value(&mut self.settings.mode,
                crate::settings::Mode::Local,
                "local — сессии на этой машине, умирают с ней").clicked() {
                changed = true;
            }
            if ui.radio_value(&mut self.settings.mode,
                crate::settings::Mode::Cloud,
                "cloud — сессии на VM Devin, живут независимо").clicked() {
                changed = true;
            }
            if self.settings.mode == crate::settings::Mode::Local {
                ui.horizontal(|ui| {
                    ui.label("модель:");
                    let cur = self.settings.model.clone();
                    egui::ComboBox::from_id_salt("modelpick")
                        .selected_text(if cur.is_empty() {
                            "дефолт CLI".to_string()
                        } else {
                            cur.clone()
                        })
                        .show_ui(ui, |ui| {
                            if ui.selectable_label(
                                self.settings.model.is_empty(),
                                "дефолт CLI").clicked() {
                                self.settings.model = String::new();
                                changed = true;
                            }
                            for (id, label) in self.models.clone() {
                                if self.settings.free_only
                                    && !label.contains("· free") {
                                    continue;
                                }
                                let text = format!("{id} — {label}");
                                if ui.selectable_label(
                                    self.settings.model == id, text).clicked() {
                                    self.settings.model = id.clone();
                                    changed = true;
                                }
                            }
                        });
                });
                if ui.checkbox(&mut self.settings.free_only,
                    "только free модели").clicked() {
                    changed = true;
                }
                ui.horizontal(|ui| {
                    let refreshing = self.models_refreshing;
                    let label = if refreshing { "опрашиваю CLI…" } else { "обновить список" };
                    if ui.add_enabled(!refreshing, egui::Button::new(label)).clicked() {
                        self.models_refreshing = true;
                        let cli = self.cli.clone();
                        std::thread::spawn(move || {
                            crate::models::refresh(&cli);
                        });
                    }
                    if !self.models_count_msg.is_empty() {
                        ui.label(egui::RichText::new(&self.models_count_msg)
                            .small().color(egui::Color32::GRAY));
                    }
                });
                // подхват результата фонового опроса
                if self.models_refreshing {
                    let m = crate::models::load_cached();
                    if !m.is_empty() {
                        self.models_count_msg = format!("{} моделей в кеше", m.len());
                        self.models = m;
                        self.models_refreshing = false;
                    }
                }
                if self.models.is_empty() {
                    ui.label(egui::RichText::new("список пуст — нажми «обновить список»")
                        .small().color(egui::Color32::GRAY));
                }
            }
            if changed {
                self.settings.save();
            }
        }

        let _ = frame;
    }
}

/// автозагрузка по согласию, решение — маркером у ящика
fn autostart_set(yes: bool, mailbox: &std::path::Path) {
    if yes {
        crate::install::autostart(true);
    }
    std::fs::write(mailbox.join("autostart_decided.txt"),
                   if yes { "yes" } else { "no" }).ok();
}
