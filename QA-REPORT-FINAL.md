# SENZO QA Report — End-to-End Audit (2026-12-28)

Runtime tested on Linux VM, Python 3.12, real server + headless Chromium (1366x768, console errors 0). Tests: **33/33 pass**.

| Area | Result | Evidence |
|---|---|---|
| Providers (8) labels/fallback/validate/model switching | PASS | tests + `/api/providers/model`; no-key = labelled MOCK |
| Real AI reply | PARTIAL | needs user's own key in app; Gemini verified earlier with user key, key never stored in repo |
| Memory CRUD + chat context injection | PASS | `/api/memory` add/list/delete/clear, UI panel, tests |
| Conversation continuity (history) | PASS | history passed to provider, test |
| GitHub read integration | PASS | live `/api/github/repo?repo=mrmohsinraza/SENZO` returned public repo data; token optional, never returned |
| GitHub write | PARTIAL | intentionally not exposed; approval-gated only |
| Files/terminal sandbox, traversal, shell block | PASS | tests |
| Natural commands Hinglish/Urdu/misspelling | PASS | tests |
| One-time agree, destructive confirm, emergency stop | PASS | tests |
| Voice wake SENZO/سینزو, push-to-talk, TTS, interruption | PASS (browser) | Chrome/Edge Web Speech; mic cancels speech |
| True local wake-word model | BLOCKED | custom openWakeWord "senzo" training needed |
| Floating orb states/drag/snap/compact/right-click | PASS (in-browser) | screenshots/video |
| Always-on-top over Windows apps + tray | PARTIAL/BLOCKED | Tauri scaffold present; Windows build needs Rust on laptop |
| Background jobs persist/cancel/recover/notify | PASS | SQLite jobs, report file, QA verify, browser notification poll |
| 4-agent loop plan/execute/QA verify | PASS (monitor+loop) | separate-model debate PARTIAL |
| Computer control | PARTIAL | DRY-RUN here (no display/pyautogui); real on Windows after requirements-control |
| Security headers, secret masking, audit log | PASS | nosniff/DENY/no-referrer/no-store, tests |
| Performance | PASS | idle RSS ~51 MB measured `/api/perf` |
| UI fit 7 screen sizes | PASS | previous fit screenshots, no overflow |

No known critical bug open. No API key in code/zip/repo (secret scan clean).
