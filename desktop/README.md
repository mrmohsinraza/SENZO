# SENZO Desktop (Phase 3)

## Abhi kya hai
- `background_service.py` — backend ko background mein rakhta hai; browser band ho tab bhi SENZO chalta hai. Windows par `pythonw desktop\background_service.py` se bina console window ke chalega. Startup par chalane ke liye is ka shortcut `shell:startup` folder mein daal do.
- `src-tauri/` — Tauri 2 desktop shell scaffold: tray icon, close karne par tray mein chhupna, window SENZO UI (127.0.0.1:8765) kholti hai.
- Wake word: UI mein Chrome/Edge Web Speech se "SENZO" sunta hai. Background wake word ke liye openWakeWord optional hai, lekin custom "senzo" model train karna hoga — abhi placeholder hai, tayyar model nahi.
- Voice: mic button (STT, ur-PK) + jawab bolna (TTS) browser se. Local Piper TTS baad mein `/api/voice/speak` hook par lagega.
- Screen awareness: default OFF. UI se permission ON karo tab hi `/api/screen/capture` screenshot leta hai, sirf local, audit log mein record.
- App launch: chrome/vscode/notepad/explorer/calculator/browser — sirf allowlist, har launch approval ke baad.

## Tauri Windows build (tumhare laptop par)
1. Rust install karo: https://rustup.rs  2. WebView2 (Windows 11 mein pehle se hota hai)
3. `cargo install tauri-cli --version "^2"`  4. `cd desktop && cargo tauri build`
Installer `src-tauri/target/release/bundle/` mein banega.
**Sach:** ye shell is Linux machine par compile/test nahi hua (Rust yahan nahi hai). Code scaffold hai; pehla Windows build tumhare laptop par hoga, error aaye to bhejna, fix kar dunga.

## Double-click build (Windows)
SENZO ke main folder mein `2-BUILD-SENZO-APP.bat` par double-click karo. Ye Rust, C++ Build Tools, WebView2 aur Tauri CLI khud install karke app build karta hai. Roz chalane ke liye `1-START-SENZO.bat` hai.
