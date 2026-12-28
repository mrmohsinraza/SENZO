# SENZO AI — Phase 3 (Desktop + Voice + Screen)

Premium Jarvis-style command center + FastAPI backend. Local only (`127.0.0.1`), GitHub par kuch publish nahi hua.

## Chalana (Windows / Linux / Mac)
```bash
cd senzo-ai
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
python run.py
```
Browser mein kholo: **http://127.0.0.1:8765**

## API key kahan daalein
Do tareeqay: (1) UI ke Providers panel mein key daal kar Save, ya (2) `.env.example` ko `.env` bana kar key likho.
Labels saaf hain: **Free Local** (Ollama/LM Studio, key nahi), **Free Quota** (Groq/Gemini/OpenRouter, limit hoti hai), **Paid** (OpenAI/Claude/Grok).
Koi key na ho to SENZO **MOCK / DEMO MODE** mein jawab dega aur screen par saaf likha aayega — jhoota AI nahi banega.
Fallback chain: pehla provider fail ho to khud aglay par shift (`SENZO_FALLBACK` in `.env`).

## Kya kaam karta hai (tested)
- Hardware detection: RAM, CPU cores, GPU/VRAM (nvidia-smi ho to), adaptive mode high/medium/low + recommendation
- Central orb + live waveform HUD, glass panels, charcoal + cyan, emergency stop hamesha screen par
- Chat with provider fallback; Ollama/LM Studio/OpenAI-compatible + Anthropic native
- Permission gate: file write/read aur terminal command pehle approval mangte hain; file sirf `workspace_files/` ke andar; terminal sirf allowlist (`echo, ls, dir, pwd, date, whoami, python`), shell operators band
- SQLite audit log + task history (`data/senzo.db`), approvals record
- 4-agent monitor: Architect, UI/UX, Lead Developer, QA
- Emergency stop: sab execution foran rukta hai, resume button se wapas

## Tests
```bash
pip install pytest httpx
python -m pytest tests/ -q
```

## Phase 3 mein naya
- Desktop: `desktop/background_service.py` (browser band ho tab bhi backend zinda), Tauri 2 shell scaffold `desktop/src-tauri/` (tray icon) — tafseel `desktop/README.md`
- Voice: mic button STT (ur-PK) + jawab bolna TTS + wake word "SENZO" (Chrome/Edge Web Speech); backend hooks `/api/voice/*`; background wake word openWakeWord optional (custom model chahiye)
- Screen awareness: default OFF, permission ON karne par hi screenshot, sirf local + audit record
- App launch allowlist (chrome/vscode/notepad/explorer/calculator/browser), har launch approval ke baad
- Provider Test button + `python scripts/test_providers.py` — bina key ke bhi endpoint check
- Bug audit fixes: terminal se `python -c` arbitrary code band, XSS escaping, key typing ke darmiyan panel refresh band, khaali message reject, symlink path traversal band

## Sach wali limits (Phase 3)
- Tauri shell is Linux machine par compile nahi hua (Rust nahi hai); Windows build tumhare laptop par hoga — `desktop/README.md` mein steps hain.
- Background wake word tayyar model ke baghair nahi chalega; UI wake word Chrome/Edge mein chalta hai.
- Screen capture Windows par Pillow ImageGrab se hoga; yahan display nahi is liye asal screenshot test nahi hua, permission gate test hua hai.
- Mouse/keyboard control abhi nahi (Phase 4).
- 4 agents abhi monitor/pipeline states hain; asal alag-model multi-agent loops Phase 5.
- API keys `data/secrets.json` mein local save hoti hain (chmod 600 jahan mumkin); OS keychain integration baad mein.
- GPU detection sirf NVIDIA (nvidia-smi) par; warna "nahi mila" saaf dikhega.

## Phase 3.1 mein naya
- Upar language selector: English / اردو / हिन्दी / Hinglish (Roman Urdu) — poori UI, voice sunna (en-US/ur-PK/hi-IN) aur jawab bolna usi zaban mein; Urdu par RTL layout. Pasand save rehti hai.
- Pehli dafa khulne par setup wizard: zaban chuno → provider + key (Free Local/Free Quota/Paid labels) → connection test → shuru. Skip par saaf Mock Mode.
- Premium UI polish: animated orb particles/rings, glass panels, suggestion chips, header clock.

## Phase 4 — Computer Control (mouse / keyboard / window)
- Workflows panel mein **Computer Control** section: mouse move/click/double/right,
  scroll, type text, Enter/Tab/Esc, Ctrl+S/C/V, window minimize/maximize/close,
  app switch. Har button pehle approval mangta hai.
- **Control permission** toggle default OFF hai; OFF ho to kuch nahi chalta.
  Window close jaisi destructive action par alag confirm checkbox bhi lagega.
- Bina `pyautogui` ke mode **DRY-RUN / SIMULATION** hai — screen par saaf likha
  aata hai, asal mouse nahi hilta.
- Asal control (Windows): `pip install -r requirements-control.txt`, SENZO chalao,
  permission ON karo, action approve karo. Mouse ko corner par le jane se
  PyAutoGUI failsafe foran rok deta hai. Emergency Stop bhi sab rok deta hai.
- Har action SQLite audit log mein record hota hai.
