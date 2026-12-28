<p align="center"><img src="assets/banner.svg" alt="SENZO — Your computer, by voice" width="100%"></p>

<p align="center"><strong>Your computer, by voice.</strong><br>Autonomous AI desktop assistant and multi-agent operating system.</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white">
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge">
  <img alt="Tests" src="https://img.shields.io/badge/Tests-33%2F33_passing-06b6d4?style=for-the-badge">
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
- **One-time agree session** — click "Ek dafa agree karo" once and commands in that session run without approval each time; destructive actions (window close, delete, overwriting a file) still ask every time, and Emergency Stop or a server restart ends the agree
- **Computer control** — mouse, keyboard, scrolling, and window actions with dry-run simulation when real control is unavailable
- **Screen awareness** — disabled by default, local-only capture after permission, recorded in the audit log
- **Emergency stop** — instantly stops execution, with resume when you are ready
- **SQLite audit log and task history** — approvals, executions, chats, and control actions are recorded locally

## 🚀 Get Started — Choose One Method

SENZO chalane ke **do tareeqay** hain. Jo asan lage wo choose karo.
There are **two ways** to run SENZO. Pick the one you prefer.

### Method 1 — Double-Click (Easiest, Windows) ⭐

Terminal likhne ki zaroorat nahi. No terminal commands needed.

| File | Kaam / Purpose |
| --- | --- |
| **`1-START-SENZO.bat`** | Roz SENZO chalane ke liye — double-click, setup khud, browser khud khulega |
| **`2-BUILD-SENZO-APP.bat`** | Desktop app (.exe) banane ke liye — Rust, Tauri sab khud install aur build |

**Roz chalana hai:**

1. Repository download/clone karo, `SENZO` folder kholo.
2. **`1-START-SENZO.bat`** par double-click karo.
3. Pehli dafa ye khud karega: Python check, `.venv` setup, zaroori cheezen install (mouse/keyboard control wala hissa bhi).
4. SENZO start hoga aur browser khud khul jayega: `http://127.0.0.1:8765`
5. Kaali window band mat karna, SENZO usi se chal raha hai. Band karna ho to us window mein `Ctrl+C` dabao.
6. Agli dafa bhi yehi file double-click karni hai, setup dobara nahi hoga.

> Python na ho to file saaf error aur download link degi. Install karte waqt **"Add python.exe to PATH"** lazmi tick karna.
> Browser mein purani screen aye to `Ctrl+Shift+R` dabao.

**Desktop app (.exe) banana hai:**

1. Internet ON rakho, **`2-BUILD-SENZO-APP.bat`** par double-click karo.
2. Kul 7 steps khud chalengay: Python, Rust, Microsoft C++ Build Tools, WebView2, Tauri CLI, SENZO icon, phir asal app build. Jo cheez pehle se hai wo dobara install nahi hogi.
3. Pehli dafa **10 se 30 minute** lag sakte hain. Window band mat karna.
4. Build ke baad installer wala folder khud khul jayega: `desktop\src-tauri\target\release\bundle` — `nsis` folder mein SENZO setup `.exe` hoga.
5. Error aye to window ruk kar wajah dikhayegi. Screenshot bhej do, fix ho jayega.

> **Zaroori note:** Desktop app SENZO backend se jurti hai. App kholne se pehle `1-START-SENZO.bat` chala kar backend ON rakho. Sirf browser mein chalana hai to desktop app banana lazmi nahi.

### Method 2 — Manual (Terminal, All Platforms)

Agar terminal pasand hai ya Linux/macOS hai, to neeche **Quick Start** ke steps follow karo.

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

## Known Limitations

- Real AI replies require a configured provider or a running local model. Without one, SENZO stays in Mock / Demo Mode.
- Voice recognition uses the Web Speech API and works best in Chrome or Edge.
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
