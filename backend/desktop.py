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
                    try:
                        from PIL import Image
                        img = Image.open(out)
                    except ImportError:
                        img = None
                    break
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

# --- JARVIS upgrade: open URL / file with default app, verified spawn ---
ALLOWED_URL_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com",
                     "google.com", "www.google.com", "github.com",
                     "www.github.com", "linkedin.com", "www.linkedin.com"}

def launch_url(url):
    from urllib.parse import urlparse
    p = urlparse(str(url).strip())
    if p.scheme not in ("http", "https") or not p.netloc:
        raise PermissionError("Sirf http/https URL khul sakta hai.")
    # Single '&' query string mein legitimate hai (maslan ?v=x&t=10) aur URL
    # shell ke baghair pass hota hai (os.startfile / argv list), is liye safe.
    # Sirf shell metacharacters block hain.
    if any(tok in str(url) for tok in (";", "&&", "||", "|", ">", "<",
                                        "`", "$(", "\n", "\r")):
        raise PermissionError("URL mein unsafe characters hain.")
    if p.hostname not in ALLOWED_URL_HOSTS:
        raise PermissionError(
            f"Ye site allowlist mein nahi: {p.hostname}. "
            f"Allowed: {sorted(ALLOWED_URL_HOSTS)}")
    key = _os_key()
    if key == "win":
        os.startfile(url)  # noqa: S606 - allowlisted URL, no shell
        store.audit("url_launched", url)
        return f"Browser mein khol diya: {url}"
    if key == "darwin":
        cmd = ["open", url]
    else:
        if not shutil.which("xdg-open"):
            raise RuntimeError("xdg-open nahi mila, browser nahi khul sakta.")
        cmd = ["xdg-open", url]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            start_new_session=(key != "win"))
    store.audit("url_launched", url)
    return f"Browser mein khol diya: {url} (process {proc.pid} start ho gaya; " \
           "page load hona browser/internet par hai)."

def _allowed_file_roots():
    roots = [os.environ.get("SENZO_ALLOWED_ROOT",
                            os.path.join(BASE, "workspace_files")),
             os.path.join(BASE, "data")]
    return [os.path.realpath(r) for r in roots]

def _safe_file_path(path):
    full = os.path.realpath(str(path))
    if not any(full == root or full.startswith(root + os.sep)
               for root in _allowed_file_roots()):
        raise PermissionError(
            "File allowed folders (workspace_files/data) se bahir hai, "
            f"nahi khulegi: {path}")
    return full

def launch_file(path):
    path = _safe_file_path(path)
    if not os.path.isfile(path):
        raise RuntimeError(f"File nahi mili: {path}")
    key = _os_key()
    if key == "win":
        os.startfile(path)  # noqa: S606 - user-approved local file
        store.audit("file_launched", path)
        return f"File default app mein khol di: {os.path.basename(path)}"
    cmd = ["open", path] if key == "darwin" else ["xdg-open", path]
    if key == "linux" and not shutil.which("xdg-open"):
        raise RuntimeError("xdg-open nahi mila.")
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    store.audit("file_launched", path)
    return f"File default app mein khol di: {os.path.basename(path)}"
