<p align="center"><img src="assets/banner.svg" alt="SENZO — Your computer, by voice" width="100%"></p>

<p align="center"><strong>Your computer, by voice.</strong><br>Autonomous AI desktop assistant and multi-agent operating system.</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white">
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge">
  <img alt="Tests" src="https://img.shields.io/badge/Tests-41%2F41_passing-06b6d4?style=for-the-badge">
  <img alt="Status" src="https://img.shields.io/badge/Status-Public-0f172a?style=for-the-badge">
</p>

Built by [Mr Mohsin Raza](https://mrmohsinraza.github.io/), BS Cyber Security student at the University of Central Punjab (UCP), Lahore, Pakistan. Project page: https://mrmohsinraza.github.io/projects/senzo/ · LinkedIn: https://www.linkedin.com/in/mr-mohsinraza/

**SENZO** is a premium, voice-enabled, hardware-aware autonomous AI desktop assistant and multi-agent command center. It combines a futuristic Jarvis-style interface with a local Python backend, universal AI provider support, permission-gated computer control, and a complete audit trail.

> SENZO runs locally first. Your API keys, memory, tasks, and audit logs stay on your machine.

## Highlights

- **Jarvis-style Command Center** — animated neural orb, live waveform, glassmorphism panels, charcoal and luminous cyan design
- **Universal AI providers** — Ollama and LM Studio (Free Local), Groq, Gemini, and OpenRouter (Free Quota), OpenAI, Anthropic Claude, and xAI Grok (Paid)
- **Automatic fallback chain** — if the primary provider fails, SENZO moves to the next configured provider
- **Hardware-aware adaptive engine** — detects RAM, CPU, and NVIDIA GPU/VRAM, then selects a high, medium, or low resource mode
- **Four-agent monitor** — Architect, UI/UX Designer, Lead Developer, and QA Engineer pipeline states
- **Voice interface** — speech-to-text, text-to-speech, and a wake-word button in Chrome or Edge
- **Four languages** — English, Urdu (RTL), Hindi, and Hinglish (Roman Urdu)
- **First-run setup wizard** — choose language, provider, and API key, test the connection, then start
- **Permission gate** — file, terminal, app-launch, screen, and computer-control actions require explicit approval
- **One-time agree session** — click "Agree once" once and commands in that session run without approval each time; destructive actions (window close, delete, overwriting a file) still ask every time, and Emergency Stop or a server restart ends the agree
- **Computer control** — mouse, keyboard, scrolling, and window actions with dry-run simulation when real control is unavailable
- **Screen awareness** — disabled by default, local-only capture after permission, recorded in the audit log
- **Emergency stop** — instantly stops execution, with resume when you are ready
- **SQLite audit log and task history** — approvals, executions, chats, and control actions are recorded locally

## Get Started — Choose One Method

There are **two ways** to run SENZO. Choose the one you prefer.

### Method 1 — Double-Click (Easiest, Windows)

No terminal commands are required.

| File | Purpose |
| --- | --- |
| **`1-START-SENZO.bat`** | Run SENZO daily — double-click, automatic setup, browser opens automatically |
| **`2-BUILD-SENZO-APP.bat`** | Build the desktop app (.exe) — Rust and Tauri install and build automatically |

**To run SENZO daily:**

1. Download or clone the repository and open the `SENZO` folder.
2. Double-click **`1-START-SENZO.bat`**.
3. On first run it automatically checks Python, creates `.venv`, and installs dependencies, including mouse and keyboard control support.
4. SENZO starts and the browser opens automatically at `http://127.0.0.1:8765`.
5. Keep the console window open while SENZO is running. Press `Ctrl+C` in that window to stop it.
6. Use the same file every day. Setup will not repeat.

> If Python is not installed, the script shows a clear error and a download link. During installation, enable **"Add python.exe to PATH"**.
> If the browser shows an old screen, press `Ctrl+Shift+R`.

**To build the desktop app (.exe):**

1. Keep the internet connected and double-click **`2-BUILD-SENZO-APP.bat`**.
2. Seven steps run automatically: Python, Rust, Microsoft C++ Build Tools, WebView2, Tauri CLI, SENZO icon generation, and the application build. Components that are already installed are skipped.
3. The first build may take **10 to 30 minutes**. Keep the window open.
4. After the build, the installer folder opens automatically: `desktop\src-tauri\target\release\bundle`. The SENZO setup `.exe` is in the `nsis` folder.
5. If an error occurs, the window stays open and shows the reason.

> **Important:** The desktop app connects to the SENZO backend. Start `1-START-SENZO.bat` first and keep the backend running before opening the app. Building the desktop app is optional if you only use SENZO in the browser.

### Method 2 — Manual (Terminal, All Platforms)

If you prefer the terminal, or you use Linux or macOS, follow the **Quick Start** steps below.

---

## Quick Start — Method 2 (Manual)

Requirements: Python 3.10 or newer.

Clone the repository. Git automatically creates a folder named `SENZO`:

```bash
git clone https://github.com/mrmohsinraza/SENZO.git
cd SENZO
python -m venv .venv
```

If you download the ZIP from GitHub instead, the extracted folder will be named `SENZO-main`. Open that folder, or rename it to `SENZO`, then run the same setup commands inside it.

Activate the virtual environment:

```bash
# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate
```

Install dependencies and start SENZO:

```bash
pip install -r requirements.txt
python run.py
```

Open your browser at:

```text
http://127.0.0.1:8765
```

On first launch, the setup wizard lets you choose a language and AI provider. You can skip provider setup and explore SENZO in clearly labelled **Mock / Demo Mode**.

## AI Provider Setup

Add API keys in either of two ways:

1. Open the **Providers** panel in the UI, paste your key, save, and run the connection test.
2. Copy `.env.example` to `.env` and add your keys there.

| Provider | Type | Notes |
| --- | --- | --- |
| Ollama | Free Local | Runs models on your own machine |
| LM Studio | Free Local | Local OpenAI-compatible server |
| Groq | Free Quota | Free tier with limits |
| Google Gemini | Free Quota | Free tier with limits, default model `gemini-flash-lite-latest` |
| OpenRouter | Free Quota | Free models and paid models, depending on selection |
| OpenAI | Paid | API billing required |
| Anthropic Claude | Paid | API billing required |
| xAI Grok | Paid | API billing required |

Never commit real API keys. The included `.gitignore` excludes `.env`, local data, and secrets.

## Desktop and Background Mode

SENZO includes a background service so the backend can stay alive after the browser is closed, plus a Tauri 2 desktop shell scaffold with a tray icon.

See [`desktop/README.md`](desktop/README.md) for Windows background startup and Tauri build steps.

## Computer Control

Computer control is **off by default**. Enable the control permission, then approve each action before it runs. Destructive actions, such as closing a window, require an additional confirmation.

Without PyAutoGUI, SENZO uses a clearly labelled **Dry-Run / Simulation** mode and does not move the real mouse.

To enable real control on Windows:

```bash
pip install -r requirements-control.txt
python run.py
```

Moving the mouse to a screen corner triggers the PyAutoGUI failsafe. The Emergency Stop button also halts execution immediately.

### Natural multi-step commands

Type or say a natural Hinglish/English command and SENZO turns it into one
approval-gated plan — app launch, a short wait, then typing:

- `Excel kholo phir usme Mohsin Raza likho`
- `Excel kholo aur us mein ye likho: Hello SENZO`
- `Notepad open karo, phir Salam likh do`
- `Open Excel and type Mohsin`

SENZO shows the plan first. Nothing runs until you press **Approve**; typing
also needs the control permission ON. Normal questions such as
"Excel kya hai?" stay normal chat.

## Security Model

- Local-only server binding (`127.0.0.1`)
- Explicit approval before file, terminal, app, screen, and control actions
- File access restricted to `workspace_files/`
- Terminal command allowlist with shell operators blocked
- Path traversal and symlink escape protection
- XSS escaping in the interface
- SQLite audit log for approvals and executions
- API keys stored locally in `data/secrets.json` with restricted permissions where supported
- No mock success presented as a real AI response

## Testing

```bash
pip install pytest httpx
python -m pytest tests/ -q
```

Provider endpoint checks without exposing keys:

```bash
python scripts/test_providers.py
```

## Project Structure

```text
SENZO/
├── backend/          FastAPI app, providers, hardware, tools, control, agents
├── frontend/         Jarvis-style command center interface
├── desktop/          Background service and Tauri shell scaffold
├── scripts/          Provider testing utilities
├── tests/            Automated test suite
├── workspace_files/  Approved file workspace
├── AUDIT-REPORT.md   Final A-Z audit report
├── 1-START-SENZO.bat        Double-click start (Windows)
├── 2-BUILD-SENZO-APP.bat    Double-click desktop app build (Windows)
├── requirements.txt
└── run.py
```

## JARVIS Agent Upgrade (2026-12-30)

- **Unified agent endpoint** `POST /api/agent/execute` — one entry point that
  detects intent, builds a step plan, applies the permission system, executes,
  and verifies. Commands understood in English, Urdu script, and Roman Urdu:
  "Open Excel", "Open YouTube", "Create notes: ...",
  "Open Excel and prepare my report", "remember that ...",
  "Excel kholo phir usme Mohsin likho phir enter dabao".
- **Verified execution** — notes and Excel report (CSV) files are created and
  checked on disk (exists + size) before SENZO reports success. App launches
  retry once on failure. SENZO never claims success without a tool result.
- **Intelligent permissions** — one Yes approves the whole multi-step plan.
  Session agree and per-tool permission scopes are remembered for the session;
  destructive actions (window close, delete, overwrite) always confirm again.
  Emergency stop clears every grant.
- **Persistent memory** — conversation history and saved memory live in SQLite
  and survive restarts and tabs. Memory is searchable with relevance ranking
  (`GET /api/memory/search`), editable (`PUT /api/memory/{id}`), and only
  relevant memories are injected into provider prompts.
- **Voice settings** — pick any installed browser/OS voice, preview it, and
  save speed and pitch (deep cinematic preset: pitch 0.8, rate 0.95).
  Continuous listening, wake word with error backoff, barge-in (mic stops
  speech), and spoken command replies. Settings persist server-side.
- **Streaming chat** — `POST /api/chat/stream` streams real provider tokens
  over SSE for OpenAI-compatible providers, with honest mock fallback.
- **Floating orb fixed** — minimize truly hides the app, orb states
  (idle/listening/thinking/speaking/executing/error) reflect real activity,
  drag with corner snap, compact command box stays on screen.
- **Unicode typing** — Urdu/Hindi text is typed on Windows through
  SendInput KEYEVENTF_UNICODE instead of ASCII-only typewrite.

## Known Limitations

- Real AI replies require a configured provider or a running local model. Without one, SENZO stays in Mock / Demo Mode.
- Voice recognition uses the Web Speech API: Chrome or Edge on localhost/HTTPS, tab or app open. It is not an OS-level always-on wake word yet, and audio is processed by the browser speech service. Urdu/Hinglish quality depends on voices installed on the machine.
- Background wake-word detection needs a trained custom openWakeWord model.
- GPU detection currently uses NVIDIA `nvidia-smi`.
- The Tauri shell must be compiled on the target Windows machine.
- Multi-agent entries currently show monitored pipeline states; independent model-per-agent loops are planned for a later phase.

## Roadmap

- Independent multi-agent execution loops with per-agent models
- OS keychain storage for API credentials
- Trained SENZO wake-word model
- Accessibility-tree and DOM-first computer control
- Packaged Windows installer

## License

SENZO is released under the [MIT License](LICENSE).

Copyright © 2026 Mohsin Raza.
