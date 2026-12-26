#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod backend;

use backend::{spawn_backend, stop_managed_child, BackendProcess};
use tauri::Manager;

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .manage(BackendProcess(std::sync::Mutex::new(None)))
        .setup(|app| {
            let handle = app.handle().clone();
            std::thread::spawn(move || {
                let state = handle.state::<BackendProcess>();
                if let Err(e) = spawn_backend(handle.clone(), state.inner()) {
                    eprintln!("Backend error: {e}");
                }
            });
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("error while building SearchStudio")
        .run(|app, event| {
            if matches!(event, tauri::RunEvent::Exit | tauri::RunEvent::ExitRequested { .. }) {
                stop_managed_child(app.state::<BackendProcess>().inner());
            }
        });
}
