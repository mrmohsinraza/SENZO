// SENZO desktop shell (Tauri 2): tray icon, window backend (127.0.0.1:8765) ko kholta hai.
// Backend alag process hai: background_service.py ya run.py pehle chalao.
// Windows build ke liye Rust + WebView2 + `cargo tauri build` chahiye (desktop/README.md).
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
use tauri::{menu::{Menu, MenuItem}, tray::TrayIconBuilder, Manager};

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .setup(|app| {
            let show = MenuItem::with_id(app, "show", "SENZO kholo", true, None::<&str>)?;
            let quit = MenuItem::with_id(app, "quit", "Band karo", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&show, &quit])?;
            TrayIconBuilder::new().menu(&menu)
                .on_menu_event(|app, e| match e.id().as_ref() {
                    "show" => { if let Some(w) = app.get_webview_window("main") { let _ = w.show(); let _ = w.set_focus(); } }
                    "quit" => app.exit(0),
                    _ => {}
                }).build(app)?;
            Ok(())
        })
        .on_window_event(|w, e| {
            // Close = tray mein chhup jao, background service chalta rahe
            if let tauri::WindowEvent::CloseRequested { api, .. } = e { api.prevent_close(); let _ = w.hide(); }
        })
        .run(tauri::generate_context!())
        .expect("SENZO shell error");
}
