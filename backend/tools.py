"""Permission-gated tools: file read/write (sandboxed) + terminal (allowlist, no shell)."""
import os, shlex, subprocess
from . import store

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.realpath(os.environ.get("SENZO_ALLOWED_ROOT", os.path.join(BASE, "workspace_files")))
os.makedirs(ROOT, exist_ok=True)
ALLOWED_COMMANDS = {"echo", "ls", "dir", "pwd", "date", "whoami"}  # python hata diya: python -c se arbitrary code chal sakta tha (bug audit fix)

def _safe_path(path):
    full = os.path.realpath(os.path.join(ROOT, path))
    if full != ROOT and not full.startswith(ROOT + os.sep):
        raise PermissionError(f"Path allowed folder se bahir hai: {path}")
    return full

CONTROL_TOOLS = ("control_mouse_move", "control_mouse_click", "control_mouse_scroll",
                 "control_type_text", "control_key_press", "control_hotkey",
                 "control_window_action", "control_app_switch")

def _validate_terminal(command):
    parts = shlex.split(command or "")
    if not parts or parts[0] not in ALLOWED_COMMANDS:
        raise PermissionError(f"Command allowlist mein nahi: {parts[0] if parts else ''}. Allowed: {sorted(ALLOWED_COMMANDS)}")
    if any(tok in command for tok in (";", "&&", "||", "|", ">", "<", "`", "$(")):
        raise PermissionError("Shell operators allowed nahi hain.")
    return parts

def request_tool(tool, params):
    if store.emergency_stopped():
        raise PermissionError("Emergency stop ON hai — nayi request bhi band hai, pehle Resume karo.")
    if tool in CONTROL_TOOLS:  # Phase 4: validate pehle, approval baad mein
        from . import control
        params = control.validate(tool[len("control_"):], params)
    elif tool == "terminal":  # final audit fix: ghalat command approval se pehle hi reject
        _validate_terminal(params.get("command", ""))
    elif tool in ("file_write", "file_read"):  # path traversal request par hi reject
        _safe_path(params.get("path", ""))
    elif tool not in ("app_launch",):
        raise ValueError(f"Unknown tool: {tool}")
    aid = store.create_approval(tool, params)
    store.audit("approval_requested", f"#{aid} {tool} {params}")
    return aid

def execute(tool, params):
    if store.emergency_stopped():
        raise PermissionError("Emergency stop ON hai — sab execution ruka hua hai.")
    if tool == "file_write":
        full = _safe_path(params["path"])
        os.makedirs(os.path.dirname(full) or ROOT, exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(params.get("content", ""))
        return f"File likh di: {params['path']} ({len(params.get('content',''))} chars)"
    if tool == "file_read":
        with open(_safe_path(params["path"]), encoding="utf-8") as f:
            return f.read()[:8000]
    if tool == "terminal":
        parts = _validate_terminal(params["command"])
        r = subprocess.run(parts, capture_output=True, text=True, timeout=15, cwd=ROOT)
        return (r.stdout + r.stderr).strip()[:4000] or f"(exit {r.returncode}, koi output nahi)"
    if tool == "app_launch":
        from . import desktop
        return desktop.launch_app(params["app"])
    if tool in CONTROL_TOOLS:
        from . import control
        return control.execute(tool[len("control_"):], params)
    raise ValueError(tool)

def decide(aid, approve):
    ap = store.get_approval(aid)
    if not ap:
        raise KeyError("Approval nahi mila")
    if ap["status"] != "pending":
        raise ValueError(f"Approval pehle hi {ap['status']} hai")
    if not approve:
        store.set_approval(aid, "rejected"); store.audit("approval_rejected", f"#{aid}")
        return {"status": "rejected", "result": "User ne mana kar diya."}
    import json
    try:
        result = execute(ap["tool"], json.loads(ap["params"]))
        store.set_approval(aid, "executed", result)
        store.audit("approval_executed", f"#{aid} {ap['tool']}")
        store.add_task("tool", f"{ap['tool']} #{aid}", "done", result)
        return {"status": "executed", "result": result}
    except Exception as e:
        store.set_approval(aid, "failed", str(e)); store.audit("approval_failed", f"#{aid}: {e}")
        return {"status": "failed", "result": str(e)}
