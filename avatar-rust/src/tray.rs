//! tray.rs — иконка в трее: кольцо твари 16x16, меню, события.
//! Иконка рисуется кодом в rgba-буфер — вид не требует файлов.

use tray_icon::menu::{Menu, MenuItem, PredefinedMenuItem};
use tray_icon::{Icon, TrayIcon, TrayIconBuilder};

pub struct Tray {
    _tray: TrayIcon,
    pub menu_quit: String,
    pub menu_showhide: String,
}

/// кольцевая тварь 32x32 rgba: синие капли кольцом, два глаза
fn creature_icon() -> Icon {
    let sz = 32usize;
    let mut rgba = vec![0u8; sz * sz * 4];
    let cx = 15.5f32;
    let cy = 15.5f32;
    // капли кольца
    for k in 0..16 {
        let a = k as f32 / 16.0 * std::f32::consts::TAU;
        let x = cx + a.cos() * 11.0;
        let y = cy + a.sin() * 11.0;
        dot(&mut rgba, sz, x, y, 2.0, [120, 170, 230, 255]);
    }
    // глаза
    dot(&mut rgba, sz, cx - 4.5, cy - 2.0, 1.6, [255, 255, 255, 255]);
    dot(&mut rgba, sz, cx + 4.5, cy - 2.0, 1.6, [255, 255, 255, 255]);
    Icon::from_rgba(rgba, sz as u32, sz as u32).expect("icon")
}

fn dot(rgba: &mut [u8], sz: usize, x: f32, y: f32, r: f32, col: [u8; 4]) {
    for dy in -4..4 {
        for dx in -4..4 {
            let px = x + dx as f32;
            let py = y + dy as f32;
            let d2 = (px - x).powi(2) + (py - y).powi(2);
            if d2 <= r * r {
                let ix = px.round() as usize;
                let iy = py.round() as usize;
                if ix < sz && iy < sz {
                    let o = (iy * sz + ix) * 4;
                    rgba[o..o + 4].copy_from_slice(&col);
                }
            }
        }
    }
}

pub fn build() -> Option<Tray> {
    let menu = Menu::new();
    let showhide = MenuItem::new("Показать / скрыть", true, None);
    let quit = MenuItem::new("Выход", true, None);
    menu.append(&showhide).ok()?;
    menu.append(&PredefinedMenuItem::separator()).ok()?;
    menu.append(&quit).ok()?;
    let tray = TrayIconBuilder::new()
        .with_menu(Box::new(menu))
        .with_tooltip("devin-avatar — присутствие")
        .with_icon(creature_icon())
        .build()
        .ok()?;
    Some(Tray {
        _tray: tray,
        menu_quit: quit.id().0.to_string(),
        menu_showhide: showhide.id().0.to_string(),
    })
}
