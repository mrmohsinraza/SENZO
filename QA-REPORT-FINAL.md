# SENZO QA Report — JARVIS Agent Upgrade (2026-12-30)

Honest results. PASS = verified by automated test or live API check in this
environment (Linux, no display, no Windows). PARTIAL/BLOCKED items need
Mohsin's Windows laptop.

| # | Acceptance test | Result | Evidence |
|---|---|---|---|
| 1 | Voice command -> application opens | PARTIAL | Command parse + launch path tested; real voice + real Excel need Windows/Chrome mic test |
| 2 | Excel opens -> data entered -> verified | PARTIAL | Report CSV created + verified on disk (test); typing into real Excel is DRY-RUN here, needs pyautogui on Windows |
| 3 | Voice command -> YouTube opens | PARTIAL | Parse + allowlist tested; browser spawn not run headless here |
| 4 | Notes created and saved | PASS | test_notes_and_report_verified_files, file verified on disk |
| 5 | One approval -> whole multi-step task | PASS | session agree + permission scope tests; destructive still confirms |
| 6 | Memory survives restart, all tabs | PASS | SQLite conversation + memory search relevance tests |
| 7 | Wake word + interruption | PARTIAL | Browser wake with backoff, barge-in implemented; real mic test BLOCKED here |
| 8 | Minimized background tasks continue | PARTIAL | Jobs persist/recover in SQLite; tray/always-on-top needs Tauri Windows build |
| 9 | Every UI control works, real status | PARTIAL | Provider duplicate-ID bug fixed, orb minimize fixed, JS syntax checked; full click-through needs browser on laptop |
| 10 | No critical bugs / fake execution | PASS | 41/41 automated tests; mock and dry-run always labelled |

## Automated tests
41 passed (pytest). Includes new JARVIS tests: YouTube/notes/report/remember
parsing, verified notes+report files, memory relevance, conversation
persistence, voice settings persistence, permission scopes with destructive
confirm, URL allowlist rejection.

## Blockers (exact)
- Real mouse/keyboard: `pip install -r requirements-control.txt` on Windows.
- Real AI: paste a new Gemini/Groq key inside SENZO only.
- Desktop app/tray/always-on-top orb: double-click `2-BUILD-SENZO-APP.bat`
  on Windows (Rust + Tauri build).
- True background wake word: train a custom openWakeWord "senzo" model.
- Premium voice quality: depends on voices installed on the Windows machine;
  pick and preview in Settings.
