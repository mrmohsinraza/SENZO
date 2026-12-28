# SENZO Final QA Report — 2026-12-28

Tests: 28/28 pass (pytest). Browser proof: console errors 0, 1366x768.

| Requirement | Status | Evidence / honest limit |
|---|---|---|
| Existing app runs, chat, providers, mock label | PASS | tests + live server |
| Floating orb states idle/listening/thinking/speaking/executing/error | PASS (web) | CSS states, /api/orb/state; screenshot+video |
| Orb drag, corner snap, position persist, click compact, dblclick restore, right-click menu, hide | PASS (web) | localStorage senzo-orb-pos/hidden |
| Always-on-top over other Windows apps, tray minimize | PARTIAL | Web orb only in browser window; Tauri shell scaffold exists, Windows build/test BLOCKED here (no Rust/Windows) |
| Background jobs persistent, cancel, recovery, report file, QA verify | PASS | /api/jobs, SQLite jobs, report in workspace_files/reports, test job done |
| Voice wake "SENZO", push-to-talk fallback, Urdu/English/Hindi/Hinglish | PARTIAL | Browser SpeechRecognition wake + mic; true local openWakeWord model BLOCKED (custom model training needed); cloud STT consent via browser |
| One-confirmation levels 1/2/3, session agree, destructive confirm | PASS | registry.level, tests |
| Agent loop understand-plan-permissions-execute-observe-verify-report, 4 agents | PARTIAL | Jobs loop + monitor real; separate-model agent debate not implemented |
| Tool registry enable/disable, timeout, verify fields | PASS | /api/tools/registry, disable test |
| Screen/computer control | PARTIAL | Permission gates PASS; real mouse BLOCKED here (no display/pyautogui), DRY-RUN labelled; Windows requirements-control needed |
| Performance | PASS | /api/perf rss ~48MB idle, GPU transform/opacity, reduced-motion |
| Security: path traversal, terminal allowlist, emergency stop, no secrets in repo | PASS | tests + secret scan |
| Provider real chat | PARTIAL | Gemini verified earlier with user key (not stored in repo); no key = labelled MOCK |
| GitHub publish | PASS | public repo, this push |

Blocked honestly: Windows Tauri compile/tray/always-on-top, custom wake-word model, real mouse/keyboard on this Linux VM, Piper local TTS.
