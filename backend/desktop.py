"""Phase 3 desktop: screen awareness (permission-gated), app launch allowlist, voice hooks."""
import base64, io, os, platform, shutil, subprocess, time
from . import store

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Sirf ye apps launch ho sakti hain, aur wo bhi approval ke baad (tools gate se).
APPS = {
    "chrome":   {"win": ["chrome"], "darwin": ["open", "-a", "Google Chrome"], "linux": ["google-chrome", "chromium", "chromium-browser"]},
    "vscode":   {"win": ["code"], "darwin": ["open", "-a", "Visual Studio Code"], "linux": ["code"]},
    "notepad":  {"win": ["notepad"], "darwin": ["open", "-a", "TextEdit"], "linux": ["gedit", "gnome-text-editor", "kate"]},
    "explorer": {"win": ["explorer"], "darwin": ["open", os.path.expanduser("~")], "linux": ["xdg-open", os.path.expanduser("~")]},
    "calculator": {"win": ["calc"], "darwin": ["open", "-a", "Calculator"], "linux": ["gnome-calculator", "kcalc"]},
    "browser":  {"win": ["cmd", "/c", "start", "https://www.google.com"], "darwin": ["open", "https://www.google.com"], "linux": ["xdg-open", "https://www.google.com"]},
    "excel":    {"win": ["cmd", "/c", "start", "", "excel"], "darwin": ["open", "-a", "Microsoft Excel"], "linux": ["libreoffice", "--calc"]},
    "word":     {"win": ["cmd", "/c", "start", "", "winword"], "darwin": ["open", "-a", "Microsoft Word"], "linux": ["libreoffice", "--writer"]},
    "powerpoint": {"win": ["cmd", "/c", "start", "", "powerpnt"], "darwin": ["open", "-a", "Microsoft PowerPoint"], "linux": ["libreoffice", "--impress"]},
}

def _os_key():
    s = platform.system().lower()
    return "win" if s.startswith("win") else "darwin" if s == "darwin" else "linux"

def list_apps():
    return [{"name": n, "available": bool(_resolve(n))} for n in APPS]

def _resolve(name):
    cmd = APPS[name][_os_key()]
    if _os_key() == "linux" and name in ("chrome", "notepad", "calculator"):
        for cand in cmd:
            if shutil.which(cand):
                return [cand]
        return None
    return cmd if shutil.which(cmd[0]) or _os_key() == "win" else None

def launch_app(name):
    if name not in APPS:
        raise PermissionError(f"App allowlist mein nahi: {name}. Allowed: {sorted(APPS)}")
    cmd = _resolve(name)
    if not cmd:
        raise RuntimeError(f"{name} is machine par nahi mila (install nahi hai).")
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=(_os_key() != "win"))
    store.audit("app_launched", name)
    return f"{name} launch kar diya gaya."

# --- Screen awareness: default OFF, user toggle kare tab hi screenshot ---
def screen_permission():
    return store.get_setting("screen_permission", "0") == "1"

def set_screen_permission(on):
    store.set_setting("screen_permission", "1" if on else "0")
    store.audit("screen_permission", "ON" if on else "OFF")
    return screen_permission()

def capture_screen():
    if store.emergency_stopped():
        raise PermissionError("Emergency stop ON hai.")
    if not screen_permission():
        raise PermissionError("Screen permission OFF hai. Pehle UI se ON karo.")
    img = None
    try:
        from PIL import ImageGrab
        img = ImageGrab.grab()
    except Exception:
        img = None
    if img is None:  # Linux fallback: scrot / ImageMagick import
        out = os.path.join(BASE, "data", "screen.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        for cmd in (["scrot", "-o", out], ["import", "-window", "root", out],
                    ["gnome-screenshot", "-f", out]):
            if shutil.which(cmd[0]):
                subprocess.run(cmd, timeout=10, capture_output=True)
                if os.path.exists(out):
                    from PIL import Image
                    img = Image.open(out); break
    if img is None:
        raise RuntimeError("Screenshot nahi ho saka: is machine par display/Pillow/scrot available nahi. "
                           "Windows par Pillow install ho to ImageGrab chalega.")
    w, h = img.size
    thumb = img.convert("RGB"); thumb.thumbnail((960, 960))
    buf = io.BytesIO(); thumb.save(buf, "JPEG", quality=70)
    store.audit("screen_captured", f"{w}x{h}")
    return {"width": w, "height": h, "ts": time.time(),
            "image_data_url": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(),
            "note": "Screenshot sirf local hai, kahin upload nahi hua."}

# --- Voice hooks ---
def voice_status():
    wake = {"openwakeword_installed": False, "wake_word": os.environ.get("SENZO_WAKE_WORD", "senzo")}
    try:
        import openwakeword  # noqa: F401
        wake["openwakeword_installed"] = True
    except Exception:
        pass
    return {"browser_stt_tts": "Web Speech API (Chrome/Edge) — mic button UI mein hai",
            "wake_word": wake,
            "backend_hooks": ["/api/voice/transcript", "/api/voice/speak"],
            "note": "Background wake word ke liye desktop/background_service.py + openWakeWord (optional) chahiye."}
