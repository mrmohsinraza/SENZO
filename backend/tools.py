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

def _validate_workflow(params):
    """Natural multi-step plan, maslan Excel kholo -> wait -> type.
    Har step allowlist se validate hota hai, approval se pehle."""
    from . import control, desktop
    steps = (params or {}).get("steps")
    if not isinstance(steps, list) or not (1 <= len(steps) <= 8):
        raise ValueError("Workflow mein 1-8 steps hone chahiyein.")
    clean = []
    for step in steps:
        if not isinstance(step, dict):
            raise ValueError("Workflow step ghalat hai.")
        action = step.get("action")
        if action == "app_launch":
            if step.get("app") not in desktop.APPS:
                raise ValueError(f"App allowlist mein nahi: {step.get('app')}")
            clean.append({"action": action, "app": step["app"]})
        elif action == "wait":
            secs = step.get("seconds", 1.5)
            if not isinstance(secs, (int, float)) or isinstance(secs, bool) \
                    or not (0 <= secs <= 10):
                raise ValueError("Wait 0-10 seconds ke andar ho.")
            clean.append({"action": action, "seconds": float(secs)})
        elif action == "open_url":
            from urllib.parse import urlparse
            u = str(step.get("url", ""))
            if urlparse(u).hostname not in desktop.ALLOWED_URL_HOSTS:
                raise ValueError(f"Site allowlist mein nahi: {u}")
            clean.append({"action": action, "url": u})
        elif action == "note_create":
            clean.append({"action": action,
                          "content": str(step.get("content", ""))[:2000]})
        elif action == "report_create":
            clean.append({"action": action,
                          "title": str(step.get("title", "SENZO Report"))[:120]})
        elif action in ("open_report",):
            clean.append({"action": action})
        elif action == "remember":
            t = str(step.get("text", "")).strip()
            if not t:
                raise ValueError("Yaad rakhne wala text khaali hai.")
            clean.append({"action": action, "text": t[:500]})
        elif action in ("type_text", "key_press", "hotkey", "mouse_scroll",
                        "window_action", "app_switch", "mouse_click"):
            p = control.validate(action, {k: v for k, v in step.items()
                                          if k != "action"})
            clean.append({"action": action, **p})
        else:
            raise ValueError(f"Workflow action allowed nahi: {action}")
    return {"steps": clean, "summary": str((params or {}).get("summary", ""))[:300]}

def _validate_terminal(command):
    parts = shlex.split(command or "")
    if not parts or parts[0] not in ALLOWED_COMMANDS:
        raise PermissionError(f"Command allowlist mein nahi: {parts[0] if parts else ''}. Allowed: {sorted(ALLOWED_COMMANDS)}")
    if any(tok in command for tok in (";", "&&", "||", "|", ">", "<", "`", "$(")):
        raise PermissionError("Shell operators allowed nahi hain.")
    return parts

def is_destructive_tool(tool, params):
    """Destructive = session agree ke bawajood har dafa confirm.
    Window band, delete key, alt+f4/ctrl+q/ctrl+w, mojooda file overwrite."""
    params = params or {}
    if tool in CONTROL_TOOLS:
        from . import control
        return control.is_destructive(tool[len("control_"):], params)
    if tool == "natural_workflow":
        from . import control
        for step in params.get("steps") or []:
            if isinstance(step, dict) and control.is_destructive(
                    step.get("action", ""), step):
                return True
        return False
    if tool == "file_write":
        try:
            return os.path.exists(_safe_path(params.get("path", "")))
        except Exception:
            return True
    return False

def request_tool(tool, params):
    from . import registry
    if not registry.enabled(tool):
        raise PermissionError(f"Tool band hai (Skills mein ON karo): {tool}")
    if store.emergency_stopped():
        raise PermissionError("Emergency stop ON hai — nayi request bhi band hai, pehle Resume karo.")
    if tool in CONTROL_TOOLS:  # Phase 4: validate pehle, approval baad mein
        from . import control
        if not control.permission():
            raise PermissionError("Control permission OFF hai. Pehle Workflows/Settings mein ON karo, phir command do.")
        params = control.validate(tool[len("control_"):], params)
    elif tool == "terminal":  # final audit fix: ghalat command approval se pehle hi reject
        _validate_terminal(params.get("command", ""))
    elif tool in ("file_write", "file_read"):  # path traversal request par hi reject
        _safe_path(params.get("path", ""))
    elif tool == "natural_workflow":
        params = _validate_workflow(params)
    elif tool == "app_launch":
        from . import desktop
        if params.get("app") not in desktop.APPS:
            raise ValueError(f"App allowlist mein nahi: {params.get('app')}. "
                             f"Allowed: {sorted(desktop.APPS)}")
    else:
        raise ValueError(f"Unknown tool: {tool}")
    aid = store.create_approval(tool, params)
    scope_ok = store.has_scope(tool) or (
        tool == "natural_workflow" and store.has_scope("natural_workflow"))
    if (store.session_agreed() or scope_ok) and not is_destructive_tool(tool, params):
        # One-time agree session: approval ka wait nahi, foran execute.
        # Record phir bhi banta hai taake audit/history saaf rahe.
        store.audit("session_auto_execute", f"#{aid} {tool}")
        try:
            result = execute(tool, params)
            store.set_approval(aid, "executed", result)
            store.add_task("tool", f"{tool} #{aid}", "done", result)
        except Exception as e:
            store.set_approval(aid, "failed", str(e))
            store.audit("approval_failed", f"#{aid}: {e}")
        return aid
    store.audit("approval_requested", f"#{aid} {tool} {params}")
    return aid

def _level(tool,params):
    from . import registry; return registry.level(tool,params)
def request_result(tool, params):
    """request_tool + status/result, API ke liye."""
    aid = request_tool(tool, params)
    ap = store.get_approval(aid) or {}
    return {"approval_id": aid, "status": ap.get("status", "pending"),
            "result": ap.get("result") or None,
            "destructive": is_destructive_tool(tool, params),
            "session_agreed": store.session_agreed(), "level": _level(tool, params)}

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
    if tool == "natural_workflow":
        import time
        from . import control, desktop
        plan = _validate_workflow(params)
        if any(s["action"] in ("type_text", "key_press", "hotkey",
                               "mouse_scroll", "window_action",
                               "app_switch", "mouse_click")
               for s in plan["steps"]) and not control.permission():
            raise PermissionError(
                "Control permission OFF hai, is liye ye kaam nahi ho sakta. "
                "Pehle Workflows mein Control permission ON karo, phir dobara bolo.")
        results = []
        last_report = None
        for step in plan["steps"]:
            if store.emergency_stopped():
                raise PermissionError("Emergency stop ON hai — workflow ruk gaya. "
                                      "Ho chuka: " + "; ".join(results))
            if step["action"] == "app_launch":
                try:
                    results.append(desktop.launch_app(step["app"]))
                except Exception:
                    import time as _t; _t.sleep(0.5)  # ek retry, error recovery
                    results.append(desktop.launch_app(step["app"]) + " (retry par)")
            elif step["action"] == "open_url":
                results.append(desktop.launch_url(step["url"]))
            elif step["action"] == "remember":
                mid = store.add_memory(step["text"])
                results.append(f"Yaad rakh liya (memory #{mid}): {step['text']}")
            elif step["action"] == "note_create":
                import datetime as _dt
                import uuid as _uuid; stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + _uuid.uuid4().hex[:6]
                rel = f"notes/note-{stamp}.txt"
                full = _safe_path(rel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                body = step.get("content") or "SENZO notes"
                with open(full, "w", encoding="utf-8") as f:
                    f.write(body + "\n")
                ok = os.path.exists(full) and os.path.getsize(full) > 0
                if not ok:
                    raise RuntimeError("Notes file verify nahi hui.")
                results.append(f"Notes save ho gaye: workspace_files/{rel} "
                               f"({os.path.getsize(full)} bytes, verified)")
            elif step["action"] == "report_create":
                import csv as _csv, datetime as _dt, io as _io
                import uuid as _uuid; stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + _uuid.uuid4().hex[:6]
                rel = f"reports/report-{stamp}.csv"
                full = _safe_path(rel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                buf = _io.StringIO(); w = _csv.writer(buf)
                w.writerow([step.get("title", "SENZO Report")])
                w.writerow(["Date", _dt.datetime.now().strftime("%Y-%m-%d %H:%M")])
                w.writerow(["Item", "Detail", "Status"])
                for t in store.list_tasks(10):
                    w.writerow([t["title"], t["kind"], t["status"]])
                with open(full, "w", encoding="utf-8", newline="") as f:
                    f.write(buf.getvalue())
                if not (os.path.exists(full) and os.path.getsize(full) > 20):
                    raise RuntimeError("Report file verify nahi hui.")
                last_report = full
                results.append(f"Report tayyar aur verified: workspace_files/{rel} "
                               f"({os.path.getsize(full)} bytes)")
            elif step["action"] == "open_report":
                if not last_report:
                    raise RuntimeError("Pehle report banao, phir kholo.")
                results.append(desktop.launch_file(last_report))
            elif step["action"] == "wait":
                time.sleep(step["seconds"])
                results.append(f"{step['seconds']}s wait kiya taake app khul jaye.")
            else:
                results.append(control.execute(
                    step["action"],
                    {k: v for k, v in step.items() if k != "action"}))
        return " | ".join(results)
    raise ValueError(tool)

def decide(aid, approve):
    ap = store.get_approval(aid)
    if not ap:
        raise KeyError("Approval nahi mila")
    if ap["status"] != "pending":
        raise ValueError(f"Approval pehle hi {ap['status']} hai")
    if approve:
        claim = store.claim_approval(aid)
        if claim != "claimed":
            raise ValueError(f"Approval {claim} hai, dobara nahi chalega.")
        from . import registry as _reg
        if not _reg.enabled(ap["tool"]):
            store.set_approval(aid, "failed", "Tool band kar diya gaya tha.")
            return {"status": "failed", "result": "Tool band hai, execute nahi kiya."}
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
