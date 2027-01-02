"""Phase 4 computer control: mouse/keyboard/window, permission-gated.

Safety model (defence in depth):
1. Master toggle `control_permission` default OFF — execute() refuses when OFF.
2. Every action goes through the approvals gate (tools.request_tool/decide).
3. Destructive actions (window close, alt+f4, ctrl+q/w, delete key) require
   params.confirm_destructive=true at request time, on top of approval.
4. Emergency stop blocks everything.
5. Coordinates/keys/text are validated and bounded.
6. When pyautogui or a display is unavailable (or SENZO_CONTROL_DRY_RUN=1),
   actions run in clearly labelled DRY-RUN simulation — nothing moves.
Real control: Windows/macOS/Linux desktop with `pip install pyautogui`.
PyAutoGUI FAILSAFE stays ON (slam mouse to a corner to abort).
"""
import os, platform, shutil, subprocess
from . import store

ACTIONS = ("mouse_move", "mouse_click", "mouse_scroll", "type_text",
           "key_press", "hotkey", "window_action", "app_switch")
BUTTONS = ("left", "right", "middle")
KEYS = set("abcdefghijklmnopqrstuvwxyz0123456789") | {
    "enter", "tab", "esc", "space", "backspace", "delete", "up", "down",
    "left", "right", "home", "end", "pageup", "pagedown", "ctrl", "alt",
    "shift", "win", "command", "f1", "f2", "f3", "f4", "f5", "f6", "f7",
    "f8", "f9", "f10", "f11", "f12", "capslock", "insert", "printscreen"}
WINDOW_ACTIONS = ("minimize", "maximize", "restore", "close")
DESTRUCTIVE_HOTKEYS = {("alt", "f4"), ("ctrl", "q"), ("ctrl", "w")}

def _pyautogui():
    if os.environ.get("SENZO_CONTROL_DRY_RUN") == "1":
        return None
    try:
        import pyautogui
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.05
        _ = pyautogui.size()  # raises when no display
        return pyautogui
    except Exception:
        return None

def permission():
    return store.get_setting("control_permission", "0") == "1"

def set_permission(on):
    store.set_setting("control_permission", "1" if on else "0")
    store.audit("control_permission", "ON" if on else "OFF")
    return permission()

def status():
    pg = _pyautogui()
    size = None
    if pg:
        try:
            s = pg.size(); size = {"width": s.width, "height": s.height}
        except Exception:
            pg = None
    return {
        "mode": "real" if pg else "dry-run",
        "mode_label": ("REAL CONTROL — mouse/keyboard asal mein chalega" if pg else
                       "DRY-RUN / SIMULATION — pyautogui ya display nahi mila, "
                       "koi asal movement nahi hogi"),
        "pyautogui_installed": pg is not None,
        "permission": permission(),
        "emergency_stop": store.emergency_stopped(),
        "screen": size, "platform": platform.system(),
        "actions": list(ACTIONS),
        "install_hint": "Asal control ke liye: pip install pyautogui "
                        "(requirements-control.txt), phir permission ON karo.",
        "failsafe": "Mouse ko screen ke corner par le jao to PyAutoGUI foran ruk jata hai.",
    }

def _coord(params, name, limit):
    v = params.get(name)
    if v is None:
        return None
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        raise ValueError(f"{name} number hona chahiye.")
    v = int(v)
    if v < 0 or v > limit:
        raise ValueError(f"{name} 0 se {limit} ke andar ho.")
    return v

def is_destructive(action, params):
    if action == "window_action" and params.get("window") == "close":
        return True
    if action == "key_press" and params.get("key") in ("delete",):
        return True
    if action == "hotkey":
        keys = {str(k).lower() for k in (params.get("keys") or [])}
        if any(set(hotkey) <= keys for hotkey in DESTRUCTIVE_HOTKEYS):
            return True
        if "x" in keys and "ctrl" in keys:  # cut
            return True
    return False

def validate(action, params):
    """Request-time validation; raises ValueError with a clear reason."""
    if action not in ACTIONS:
        raise ValueError(f"Unknown control action: {action}. Allowed: {list(ACTIONS)}")
    params = dict(params or {})
    st = status()
    max_x = (st["screen"] or {}).get("width", 10000)
    max_y = (st["screen"] or {}).get("height", 10000)
    if action in ("mouse_move", "mouse_click"):
        if _coord(params, "x", max_x) is None or _coord(params, "y", max_y) is None:
            raise ValueError("x aur y dono chahiyein.")
    if action == "mouse_click":
        if params.get("button", "left") not in BUTTONS:
            raise ValueError(f"button {BUTTONS} mein se ho.")
        if params.get("clicks", 1) not in (1, 2):
            raise ValueError("clicks 1 ya 2 ho sakta hai.")
    if action == "mouse_scroll":
        amt = params.get("amount")
        if not isinstance(amt, (int, float)) or isinstance(amt, bool) or amt == 0 or abs(amt) > 2000:
            raise ValueError("amount -2000..2000 (0 ke ilawa) ho. Positive upar, negative neeche.")
        if (params.get("x") is None) != (params.get("y") is None):
            raise ValueError("scroll ke liye x aur y dono ya dono nahi.")
        _coord(params, "x", max_x); _coord(params, "y", max_y)
    if action == "type_text":
        text = params.get("text", "")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text khaali hai.")
        if len(text) > 500:
            raise ValueError("text 500 characters se zyada nahi ho sakta.")
    if action == "key_press" and params.get("key") not in KEYS:
        raise ValueError(f"key allowlist mein nahi: {params.get('key')}")
    if action == "hotkey":
        keys = params.get("keys") or []
        if not (2 <= len(keys) <= 3) or any(k not in KEYS for k in keys):
            raise ValueError("hotkey 2-3 allowed keys ka ho, maslan ['ctrl','s'].")
    if action == "window_action" and params.get("window") not in WINDOW_ACTIONS:
        raise ValueError(f"window {WINDOW_ACTIONS} mein se ho.")
    if is_destructive(action, params) and params.get("confirm_destructive") is not True:
        raise ValueError("Ye destructive action hai (window band/delete). "
                         "Pehle confirm_destructive=true bhejo, phir approval bhi lagega.")
    return params

def _describe(action, p):
    return {
        "mouse_move": f"Mouse move ({p.get('x')}, {p.get('y')})",
        "mouse_click": f"Mouse {p.get('button','left')} click x{p.get('clicks',1)} ({p.get('x')}, {p.get('y')})",
        "mouse_scroll": f"Scroll {p.get('amount')}",
        "type_text": f"Type text ({len(p.get('text',''))} chars)",
        "key_press": f"Key press: {p.get('key')}",
        "hotkey": "Hotkey: " + "+".join(p.get("keys") or []),
        "window_action": f"Window {p.get('window')}",
        "app_switch": "App switch (Alt+Tab)",
    }[action]

def execute(action, params):
    if store.emergency_stopped():
        raise PermissionError("Emergency stop ON hai — computer control ruka hua hai.")
    if not permission():
        raise PermissionError("Control permission OFF hai. Pehle UI se ON karo, "
                              "phir approval ke baad action chalega.")
    p = validate(action, params)
    desc = _describe(action, p)
    pg = _pyautogui()
    if pg is None:
        store.audit("control_dry_run", f"{action} {desc}")
        return (f"[DRY-RUN / SIMULATION] {desc} — asal mouse/keyboard nahi chala "
                f"(pyautogui/display nahi mila). Windows par pyautogui install "
                f"karne se yehi action asal mein hoga.")
    try:
        if action == "mouse_move":
            pg.moveTo(p["x"], p["y"], duration=0.25)
        elif action == "mouse_click":
            pg.click(p["x"], p["y"], clicks=p.get("clicks", 1),
                     button=p.get("button", "left"), interval=0.15)
        elif action == "mouse_scroll":
            if p.get("x") is not None:
                pg.moveTo(p["x"], p["y"], duration=0.15)
            pg.scroll(int(p["amount"]))
        elif action == "type_text":
            if all(ord(ch) < 128 for ch in p["text"]):
                pg.typewrite(p["text"], interval=0.02)
            elif platform.system().lower().startswith("win"):
                _type_unicode_windows(p["text"])  # Urdu/Hindi asal typing
            else:
                # Non-Windows unicode: clipboard paste best-effort
                try:
                    import pyperclip
                    pyperclip.copy(p["text"]); pg.hotkey("ctrl", "v")
                except Exception:
                    pg.write(p["text"], interval=0.02)
        elif action == "key_press":
            pg.press(p["key"])
        elif action == "hotkey":
            pg.hotkey(*p["keys"])
        elif action == "app_switch":
            pg.hotkey("alt", "tab")
        elif action == "window_action":
            _window_action(pg, p["window"])
    except Exception as e:
        if type(e).__name__ == "FailSafeException":
            store.audit("control_failsafe", desc)
            raise PermissionError("Failsafe trigger hua (mouse corner par gaya) — action ruk gaya.")
        raise
    store.audit("control_executed", f"{action} {desc}")
    return f"[REAL] {desc} — ho gaya."


def _window_action(pg, window):
    """OS-aware window action. Windows Alt+Space menu sirf Windows par;
    macOS Cmd+M/Cmd+W; Linux wmctrl, warna saaf unsupported message."""
    system = platform.system().lower()
    if system.startswith("win"):
        pg.hotkey("alt", "space")
        pg.press({"minimize": "n", "maximize": "x",
                  "restore": "r", "close": "c"}[window])
    elif system == "darwin":
        if window == "minimize":
            pg.hotkey("command", "m")
        elif window == "close":
            pg.hotkey("command", "w")
        else:
            raise RuntimeError(
                f"macOS par window {window} ka standard shortcut nahi hai "
                "(sirf minimize Cmd+M aur close Cmd+W supported hain).")
    else:  # Linux
        wmctrl = shutil.which("wmctrl")
        if not wmctrl:
            raise RuntimeError(
                "Linux par window action ke liye wmctrl chahiye "
                "(sudo apt install wmctrl); abhi unsupported hai.")
        cmds = {
            "minimize": [wmctrl, "-r", ":ACTIVE:", "-b", "add,hidden"],
            "maximize": [wmctrl, "-r", ":ACTIVE:", "-b",
                         "add,maximized_vert,maximized_horz"],
            "restore": [wmctrl, "-r", ":ACTIVE:", "-b",
                        "remove,maximized_vert,maximized_horz,hidden"],
            "close": [wmctrl, "-c", ":ACTIVE:"],
        }
        subprocess.run(cmds[window], timeout=5, capture_output=True)

def _type_unicode_windows(text):
    """Windows SendInput KEYEVENTF_UNICODE — Urdu/Hindi characters asal type."""
    import ctypes
    user32 = ctypes.windll.user32
    KEYEVENTF_UNICODE, KEYEVENTF_KEYUP = 0x0004, 0x0002
    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort),
                    ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]
    class INPUT(ctypes.Structure):
        _fields_ = [("type", ctypes.c_ulong), ("ki", KEYBDINPUT),
                    ("padding", ctypes.c_ubyte * 8)]
    for ch in text:
        for flags in (KEYEVENTF_UNICODE, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP):
            inp = INPUT(type=1, ki=KEYBDINPUT(0, ord(ch), flags, 0, None))
            user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
