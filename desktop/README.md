# SENZO Desktop

## Current Components
- `background_service.py` keeps the backend running in the background, so SENZO continues working when the browser is closed. On Windows, run it without a console window with `pythonw desktop\background_service.py`. To start it with Windows, place a shortcut in the `shell:startup` folder.
- `src-tauri/` is the Tauri 2 desktop shell: system tray icon, close-to-tray behavior, and a window that opens the SENZO interface at `127.0.0.1:8765`.
- Wake word: the interface listens for "SENZO" through Chrome or Edge Web Speech. Background wake-word detection can use openWakeWord, but a custom "senzo" model must be trained. This is currently a placeholder, not a ready model.
- Voice: microphone speech recognition and spoken replies run in the browser. Local Piper text-to-speech can be connected later through the `/api/voice/speak` hook.
- Screen awareness is off by default. Screenshots are captured locally through `/api/screen/capture` only after permission is enabled in the interface, and every capture is recorded in the audit log.
- App launch supports an allowlist only: Chrome, VS Code, Notepad, Explorer, Calculator, and the default browser. Every launch requires approval under the active permission policy.

## Building on Windows (Easiest)
Double-click `2-BUILD-SENZO-APP.bat` in the main SENZO folder. It installs Rust, C++ Build Tools, WebView2, and the Tauri CLI automatically, then builds the app. Use `1-START-SENZO.bat` to run SENZO daily.

## Building on Windows (Manual)
1. Install Rust from https://rustup.rs.
2. Install WebView2. It is included with Windows 11.
3. Run `cargo tauri build` from `desktop/src-tauri`.
4. The installer is created in `src-tauri/target/release/bundle/`.

Note: this shell has not been compiled or tested on the Linux development machine because Rust is not available there. The first Windows build must run on a Windows computer.
