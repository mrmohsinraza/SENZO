import os, sys, tempfile
os.environ["SENZO_DATA_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend import hardware, providers, store, tools  # noqa: E402

def test_hardware_adaptive():
    h = hardware.detect()
    assert h["adaptive_mode"] in ("high", "medium", "low") and h["cpu_cores"]

def test_provider_labels_honest():
    labels = {p["name"]: p["label"] for p in providers.status()}
    assert labels["ollama"] == "Free Local" and labels["lmstudio"] == "Free Local"
    assert labels["groq"] == "Free Quota" and labels["openai"] == "Paid"
    assert labels["anthropic"] == "Paid"

def test_mock_when_no_key(monkeypatch):
    for n in providers.PROVIDERS:
        monkeypatch.setenv(f"{n.upper()}_API_KEY", "")
    # local providers unreachable in test env -> mock, clearly labelled
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:9/v1")
    monkeypatch.setenv("LMSTUDIO_BASE_URL", "http://127.0.0.1:9/v1")
    r = providers.chat("salam")
    assert r["mock"] is True and "MOCK" in r["reply"]

def test_permission_gate_and_audit():
    aid = tools.request_tool("file_write", {"path": "t.txt", "content": "hi"})
    assert store.get_approval(aid)["status"] == "pending"
    out = tools.decide(aid, approve=True)
    assert out["status"] == "executed"
    assert any(a["event"] == "approval_executed" for a in store.list_audit())

def test_reject_and_path_traversal():
    # final audit: traversal / ghalat command approval se pehle hi reject
    for tool, params in [("file_write", {"path": "../evil.txt", "content": "x"}),
                         ("terminal", {"command": "rm -rf /"})]:
        try:
            tools.request_tool(tool, params); assert False
        except PermissionError:
            pass
    aid3 = tools.request_tool("terminal", {"command": "echo ok"})
    assert tools.decide(aid3, approve=False)["status"] == "rejected"

def test_emergency_stop_blocks():
    store.set_emergency_stop(True)
    try:
        try:
            tools.request_tool("terminal", {"command": "echo ok"}); assert False
        except PermissionError:
            pass
    finally:
        store.set_emergency_stop(False)

def test_api_endpoints():
    from fastapi.testclient import TestClient
    from backend.app import app
    c = TestClient(app)
    assert c.get("/api/health").json()["app"] == "SENZO"
    assert c.get("/").status_code == 200
    assert len(c.get("/api/agents").json()["agents"]) == 4
    r = c.post("/api/tools/request", json={"tool": "terminal", "params": {"command": "echo hi"}})
    aid = r.json()["approval_id"]
    assert c.post(f"/api/tools/decide/{aid}", json={"approve": True}).json()["status"] == "executed"

def test_phase3_screen_permission_default_off():
    from backend import desktop
    desktop.set_screen_permission(False)
    try:
        desktop.capture_screen(); assert False, "permission ke baghair capture nahi hona chahiye"
    except PermissionError:
        pass

def test_phase3_app_allowlist():
    from backend import desktop
    assert {a["name"] for a in desktop.list_apps()} >= {"chrome", "vscode"}
    try:
        tools.request_tool("app_launch", {"app": "evil_app"}); assert False
    except ValueError:
        pass

def test_phase3_terminal_python_blocked():
    try:
        tools.request_tool("terminal", {"command": "python3 -c 'print(1)'"}); assert False
    except PermissionError:
        pass

def test_phase3_provider_validate_no_key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "")
    # secrets file mein purani key ho sakti hai; env empty + store check
    if not store.get_secret("groq"):
        r = providers.validate_provider("groq")
        assert r["status"] == "needs_key" and r["label"] == "Free Quota"

def test_phase3_api():
    from fastapi.testclient import TestClient
    from backend.app import app
    c = TestClient(app)
    assert c.get("/api/health").json()["phase"] == "4"
    assert c.get("/api/voice/status").status_code == 200
    assert c.get("/api/desktop/apps").status_code == 200
    assert c.post("/api/screen/capture").status_code in (403, 503)
    assert c.post("/api/chat", json={"message": "  "}).status_code == 400


def test_phase31_settings_language_wizard():
    from fastapi.testclient import TestClient
    from backend.app import app
    c = TestClient(app)
    r = c.post("/api/settings", json={"language": "ur", "setup_done": True, "provider": "groq"})
    assert r.status_code == 200 and r.json()["language"] == "ur" and r.json()["setup_done"] is True
    assert c.post("/api/settings", json={"language": "xx"}).status_code == 400
    assert c.get("/api/settings").json()["provider"] == "groq"
    html = c.get("/").text
    for token in ("langsel", "wizard", "hi-IN", "ur-PK", "en-US", "hinglish", "Roman Urdu"):
        assert token in html


def test_hinglish_language():
    from fastapi.testclient import TestClient
    from backend.app import app
    c = TestClient(app)
    r = c.post("/api/settings", json={"language": "hinglish", "setup_done": True})
    assert r.status_code == 200 and r.json()["language"] == "hinglish"

def test_gemini_default_model(monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    assert providers.PROVIDERS["gemini"]["model"] == "gemini-flash-lite-latest"
    assert providers.env_model("gemini") == "gemini-flash-lite-latest"
    gemini = [p for p in providers.status() if p["name"] == "gemini"][0]
    assert gemini["model"] == "gemini-flash-lite-latest" and gemini["label"] == "Free Quota"


# --- Phase 4 computer control ---
def test_phase4_dry_run_labelled_and_gated(monkeypatch):
    from backend import control
    monkeypatch.setenv("SENZO_CONTROL_DRY_RUN", "1")
    control.set_permission(False)
    try:  # permission OFF: request hi nahi banti (full-check fix)
        tools.request_tool("control_mouse_click", {"x": 10, "y": 10}); assert False
    except PermissionError as e:
        assert "Control permission OFF" in str(e)
    control.set_permission(True)
    try:
        aid = tools.request_tool("control_mouse_click", {"x": 10, "y": 10})
        out = tools.decide(aid, approve=True)
        assert out["status"] == "executed" and "DRY-RUN" in out["result"]
        assert any(a["event"] == "control_dry_run" for a in store.list_audit())
        assert control.status()["mode"] == "dry-run"
    finally:
        control.set_permission(False)

def test_phase4_validation_and_destructive():
    from backend import control
    for bad in [("mouse_click", {"x": -1, "y": 0}), ("key_press", {"key": "evil"}),
                ("type_text", {"text": "x" * 501}), ("hotkey", {"keys": ["ctrl"]}),
                ("mouse_scroll", {"amount": 0}), ("window_action", {"window": "explode"})]:
        try:
            control.validate(*bad); assert False, bad
        except ValueError:
            pass
    # destructive: confirm ke baghair request hi reject
    control.set_permission(True)
    try:
        tools.request_tool("control_window_action", {"window": "close"}); assert False
    except ValueError as e:
        assert "destructive" in str(e)
    aid = tools.request_tool("control_window_action",
                             {"window": "close", "confirm_destructive": True})
    assert tools.decide(aid, approve=False)["status"] == "rejected"
    control.set_permission(False)

def test_phase4_emergency_stop_blocks_control(monkeypatch):
    from backend import control
    monkeypatch.setenv("SENZO_CONTROL_DRY_RUN", "1")
    control.set_permission(True); store.set_emergency_stop(True)
    try:
        # final audit fix: emergency mein nayi request bhi reject hoti hai
        try:
            tools.request_tool("control_key_press", {"key": "enter"})
            assert False, "emergency mein request nahi banni chahiye"
        except PermissionError as e:
            assert "Emergency stop" in str(e)
    finally:
        store.set_emergency_stop(False); control.set_permission(False)

def test_final_audit_early_validation():
    # ghalat terminal / traversal approval banne se pehle hi reject
    for tool, params in [
        ("terminal", {"command": "echo x; rm -rf /"}),
        ("terminal", {"command": "python -c 'print(1)'"}),
        ("file_write", {"path": "../evil.txt", "content": "x"}),
        ("file_read", {"path": "../../etc/passwd"}),
    ]:
        try:
            tools.request_tool(tool, params)
            assert False, f"{tool} {params} reject hona chahiye tha"
        except (PermissionError, ValueError):
            pass

def test_phase4_api(monkeypatch):
    monkeypatch.setenv("SENZO_CONTROL_DRY_RUN", "1")
    from fastapi.testclient import TestClient
    from backend.app import app
    c = TestClient(app)
    s = c.get("/api/control/status").json()
    assert s["mode"] == "dry-run" and "DRY-RUN" in s["mode_label"]
    assert c.post("/api/control/request",  # permission OFF par request reject
                  json={"action": "mouse_move", "params": {"x": 5, "y": 5}}).status_code == 400
    c.post("/api/control/permission", json={"enabled": True})  # alias bhi chalta hai
    assert c.post("/api/control/request",
                  json={"action": "window_action", "params": {"window": "close"}}).status_code == 400
    r = c.post("/api/control/request", json={"action": "mouse_move", "params": {"x": 5, "y": 5}})
    assert r.status_code == 200 and r.json()["status"] == "pending"
    html = c.get("/").text
    for token in ("COMPUTER CONTROL", "ctlReq", "controlToggle", "ctl-confirm"):
        assert token in html

# --- Natural multi-step commands: "Excel kholo phir usme Mohsin likho" ---
def test_natural_command_parse_hinglish():
    from backend.commands import parse_natural_command as parse
    plan = parse("Excel kholo phir usme Mohsin Raza likho")
    assert [s["action"] for s in plan["steps"]] == ["app_launch", "wait", "type_text"]
    assert plan["steps"][0]["app"] == "excel"
    assert plan["steps"][2]["text"] == "Mohsin Raza"
    assert parse("Excel kholo aur us mein ye likho: Hello SENZO")["text"] == "Hello SENZO"
    assert parse("Open Excel and type Mohsin")["text"] == "Mohsin"
    assert parse("Notepad open karo, phir Salam likh do")["app"] == "notepad"
    assert parse("Excel kholo")["steps"] == [{"action": "app_launch", "app": "excel"}]
    assert parse("Excel kholo phir likho")["needs_text"] is True
    # Normal chat command nahi banti
    assert parse("Excel kya hai?") is None
    assert parse("mujhe Excel seekhna hai") is None
    assert parse("salam, kya haal hai") is None

def test_natural_workflow_one_approval_executes_steps(monkeypatch):
    from backend import control, desktop
    monkeypatch.setenv("SENZO_CONTROL_DRY_RUN", "1")
    launched = []
    monkeypatch.setattr(desktop, "launch_app",
                        lambda name: launched.append(name) or f"{name} launch kar diya gaya.")
    control.set_permission(True)
    try:
        from fastapi.testclient import TestClient
        from backend.app import app
        c = TestClient(app)
        r = c.post("/api/commands/request",
                   json={"message": "Excel kholo phir usme Mohsin Raza likho"}).json()
        assert r["matched"] is True and r["approval_id"]
        assert "Mohsin Raza" in r["summary"]
        out = c.post(f"/api/tools/decide/{r['approval_id']}",
                     json={"approve": True}).json()
        assert out["status"] == "executed"
        assert launched == ["excel"]           # pehle Excel khula
        assert "DRY-RUN" in out["result"]      # phir type step chala (labelled)
        # Normal chat match nahi hoti
        assert c.post("/api/commands/request",
                      json={"message": "Excel kya hai?"}).json() == {"matched": False}
        html = c.get("/").text
        assert "/api/commands/request" in html
    finally:
        control.set_permission(False)

def test_natural_workflow_permission_and_validation(monkeypatch):
    from backend import control
    monkeypatch.setenv("SENZO_CONTROL_DRY_RUN", "1")
    control.set_permission(False)
    from fastapi.testclient import TestClient
    from backend.app import app
    c = TestClient(app)
    r = c.post("/api/commands/request",
               json={"message": "Excel kholo phir Mohsin likho"}).json()
    assert r["needs_permission"] is True and "approval_id" not in r
    # Ghalat steps approval se pehle reject
    for steps in ([{"action": "app_launch", "app": "evil"}],
                  [{"action": "type_text", "text": "x" * 501}],
                  [{"action": "wait", "seconds": 99}],
                  [{"action": "terminal", "command": "rm"}]):
        try:
            tools.request_tool("natural_workflow", {"steps": steps}); assert False
        except ValueError:
            pass

def test_natural_full_hinglish_one_breath():
    """Mohsin jese bolta hai, ek lambi command, ek hi plan."""
    from backend.commands import parse_natural_command as parse
    plan = parse("senzo bhai zara excel khol do phir usme mera naam "
                 "Mohsin Raza likh do phir enter dabao aur save kar do")
    assert [s["action"] for s in plan["steps"]] == [
        "app_launch", "wait", "type_text", "key_press", "hotkey"]
    assert plan["text"] == "Mohsin Raza"
    assert plan["steps"][-1]["keys"] == ["ctrl", "s"]
    # ghalat spelling bhi chalti hai
    assert parse("eksel khol do")["app"] == "excel"
    assert parse("krom kholo youtube likho enter dabao")["steps"][-1]["key"] == "enter"
    # chhote kaam bhi natural
    assert parse("neeche scroll karo")["steps"][0]["amount"] < 0
    assert parse("copy karo phir paste karo")["steps"][1]["keys"] == ["ctrl", "v"]
    assert parse("window band kar do")["steps"][0]["confirm_destructive"] is True
    assert parse("ایکسل کھولو پھر محسن لکھو")["app"] == "excel"
    # sawal command nahi banta
    assert parse("file save kaise karun") is None
    assert parse("copy kya hai") is None

def test_left_rail_has_labels_and_voice_is_continuous():
    html = open("frontend/index.html", encoding="utf-8").read()
    assert "rail:['Home','Chat','Agents','Tools'" in html
    assert "<small>${esc(rl[i]||v)}</small>" in html
    assert "r.continuous=true" in html and "4000" in html

def test_one_time_agree_session():
    """Ek dafa agree -> commands bina approval; destructive phir bhi confirm;
    emergency stop agree khatam kar deta hai."""
    from fastapi.testclient import TestClient
    from backend import control
    from backend.app import app
    c = TestClient(app)
    store.set_session_agree(False); store.set_emergency_stop(False)
    try:
        # agree OFF: normal approval gate
        r = c.post("/api/tools/request", json={"tool": "terminal",
                   "params": {"command": "echo pehle"}}).json()
        assert r["status"] == "pending"
        # ek dafa agree
        assert c.post("/api/session/agree", json={"agree": True}).json()["session_agreed"] is True
        assert c.get("/api/health").json()["session_agreed"] is True
        # ab command foran execute, approval wait nahi
        r = c.post("/api/tools/request", json={"tool": "terminal",
                   "params": {"command": "echo senzo-agree"}}).json()
        assert r["status"] == "executed" and "senzo-agree" in r["result"]
        # natural command bhi bina approval (control ON, dry-run yahan)
        control.set_permission(True)
        r = c.post("/api/commands/request",
                   json={"message": "neeche scroll karo"}).json()
        assert r["matched"] is True and r["status"] == "executed", r
        # destructive: window band phir bhi pending confirm
        r = c.post("/api/commands/request",
                   json={"message": "window band kar do"}).json()
        assert r["status"] == "pending" and r["destructive"] is True, r
        assert tools.decide(r["approval_id"], approve=False)["status"] == "rejected"
        # mojooda file overwrite bhi destructive confirm
        r = c.post("/api/tools/request", json={"tool": "file_write",
                   "params": {"path": "t.txt", "content": "overwrite"}}).json()
        assert r["status"] == "pending" and r["destructive"] is True
        tools.decide(r["approval_id"], approve=False)
        # emergency stop: agree khatam, resume par wapas nahi aata
        c.post("/api/emergency-stop")
        assert store.session_agreed() is False
        c.post("/api/emergency-resume")
        assert c.get("/api/session/agree").json()["session_agreed"] is False
        r = c.post("/api/tools/request", json={"tool": "terminal",
                   "params": {"command": "echo baad"}}).json()
        assert r["status"] == "pending"
        tools.decide(r["approval_id"], approve=False)
        # frontend mein agree button hai
        html = open("frontend/index.html", encoding="utf-8").read()
        assert "Ek dafa agree karo" in html and "toggleAgree" in html
    finally:
        store.set_session_agree(False); store.set_emergency_stop(False)
        control.set_permission(False)

def test_final_registry_levels_and_disable():
    from backend import registry
    assert registry.level("file_read") == 1
    assert registry.level("terminal") == 2
    assert registry.level("control_window_action", {"window": "close"}) == 3
    registry.set_enabled("terminal", False)
    try:
        try:
            tools.request_tool("terminal", {"command": "echo x"}); assert False
        except PermissionError:
            pass
    finally:
        registry.set_enabled("terminal", True)

def test_final_background_job_and_wake():
    import time
    from fastapi.testclient import TestClient
    from backend.app import app
    c = TestClient(app)
    assert c.post("/api/voice/wake", json={"text": "SENZO excel kholo"}).json()["command"] == "excel kholo"
    assert c.post("/api/voice/wake", json={"text": "hello"}).json()["wake"] is False
    assert c.get("/api/tools/registry").json()["tools"]
    assert c.get("/api/perf").json()["uptime_s"] >= 0
    r = c.post("/api/jobs", json={"title": "test research report"})
    jid = r.json()["job"]["id"]
    for _ in range(50):
        j = [x for x in c.get("/api/jobs").json()["jobs"] if x["id"] == jid][0]
        if j["status"] in ("done", "mock", "failed", "cancelled"): break
        time.sleep(0.2)
    assert j["status"] in ("done", "mock") and "Report:" in j["result"]  # mock labelled, fake done nahi
    html = c.get("/").text
    for token in ('id="forb"', "minimizeToOrb", "senzo-orb-pos", "prefers-reduced-motion", "compactSend"):
        assert token in html


def test_full_check_aliases_and_jobs_api():
    from fastapi.testclient import TestClient
    from backend.app import app
    c = TestClient(app)
    assert c.post("/api/commands/request", json={"text": "Excel kya hai?"}).json()["matched"] is False
    assert c.post("/api/screen/permission", json={"enabled": False}).status_code == 200
    r = c.post("/api/jobs", json={"goal": "alias report"})
    assert r.status_code == 200 and r.json()["job"]["title"] == "alias report"

def _client():
    from fastapi.testclient import TestClient
    from backend.app import app
    return TestClient(app)

def test_memory_crud():
    client=_client()
    r=client.post("/api/memory",json={"text":"mera naam Mohsin hai"}); assert r.status_code==200
    mid=r.json()["id"]; assert any(m["id"]==mid for m in client.get("/api/memory").json()["memory"])
    assert client.delete(f"/api/memory/{mid}").json()["ok"] is True
    assert client.post("/api/memory",json={"text":"  "}).status_code==400

def test_model_switching():
    client=_client()
    r=client.post("/api/providers/model",json={"provider":"gemini","model":"gemini-flash-lite-latest"})
    assert r.json()["model"]=="gemini-flash-lite-latest"
    assert client.post("/api/providers/model",json={"provider":"nope","model":"x"}).status_code==400

def test_github_validation_and_status():
    client=_client()
    assert client.get("/api/github/repo",params={"repo":"bad repo!"}).status_code==400
    store.set_secret("github", "audit-secret-value")
    try:
        st=client.get("/api/github/status").json()
    finally:
        store.set_secret("github", "")
    assert set(st) == {"configured", "note"}
    assert st["configured"] is True and isinstance(st["note"], str)
    assert not any(k in st for k in ("token", "secret", "key"))
    assert all("audit-secret-value" not in str(v) for v in st.values())

def test_chat_history_and_security_headers():
    client=_client()
    r=client.post("/api/chat",json={"message":"aur batao","history":[{"role":"user","content":"hi"},{"role":"assistant","content":"hello"}]})
    assert r.status_code==200 and r.json()["mock"] is True
    assert r.headers.get("x-content-type-options")=="nosniff"

# --- JARVIS upgrade acceptance tests ---
import pytest as _pytest
@_pytest.fixture()
def client():
    from fastapi.testclient import TestClient
    from backend.app import app
    return TestClient(app)

def test_youtube_notes_report_remember_parse():
    from backend.commands import parse_natural_command as P
    assert P("SENZO, open YouTube")["steps"][0]["url"] == "https://www.youtube.com"
    assert P("YouTube kholo")["intent"] == "open_site"
    assert P("Create notes: kal meeting hai")["steps"][0]["action"] == "note_create"
    r = P("Open Excel and prepare my report")
    assert [s["action"] for s in r["steps"]] == ["report_create", "open_report"]
    assert P("remember that my colour is cyan")["intent"] == "remember"
    assert P("Excel kya hai?") is None

def test_notes_and_report_verified_files(client):
    client.post("/api/session/agree", json={"agree": True})
    r = client.post("/api/agent/execute",
                    json={"message": "Create notes: acceptance test note"})
    assert r.json()["status"] == "executed"
    assert "verified" in r.json()["result"]
    r2 = client.post("/api/agent/execute",
                     json={"message": "prepare my report"})
    assert r2.json()["status"] == "executed"
    assert "verified" in r2.json()["result"]
    client.post("/api/session/agree", json={"agree": False})

def test_memory_search_relevance_and_persistence(client):
    client.post("/api/memory", json={"text": "Mohsin ka favourite colour cyan hai"})
    client.post("/api/memory", json={"text": "UCP university Lahore mein hai"})
    r = client.get("/api/memory/search", params={"q": "favourite colour"})
    texts = [m["text"] for m in r.json()["memory"]]
    assert texts and "cyan" in texts[0]
    from backend import store
    assert store.relevant_memory("colour kya hai")[0]["text"].find("cyan") >= 0

def test_conversation_persists_and_clears(client):
    client.post("/api/agent/execute", json={"message": "hello senzo test"})
    conv = client.get("/api/conversation").json()["conversation"]
    assert any("hello senzo test" in c["content"] for c in conv)
    client.post("/api/conversation/clear")
    assert client.get("/api/conversation").json()["conversation"] == []

def test_remember_command_and_voice_settings(client):
    client.post("/api/session/agree", json={"agree": True})
    r = client.post("/api/agent/execute",
                    json={"message": "remember that I study cyber security"})
    assert r.json()["status"] == "executed"
    client.post("/api/session/agree", json={"agree": False})
    v = client.post("/api/voice/settings",
                    json={"rate": 0.9, "pitch": 0.75, "continuous": True})
    assert v.json()["rate"] == 0.9 and v.json()["pitch"] == 0.75
    assert client.get("/api/voice/settings").json()["continuous"] is True

def test_permission_scope_and_destructive_still_confirms(client):
    import os as _os
    _f = _os.path.join("workspace_files", "scope-test-new.txt")
    if _os.path.exists(_f): _os.remove(_f)
    client.post("/api/permissions/grant", json={"scope": "file_write"})
    r = client.post("/api/tools/request",
                    json={"tool": "file_write",
                          "params": {"path": "scope-test-new.txt", "content": "x"}})
    assert r.json()["status"] == "executed"  # scope yaad raha, dobara nahi poocha
    client.post("/api/control/permission", json={"on": True})
    r2 = client.post("/api/control/request",
                     json={"action": "window_action",
                           "params": {"window": "close",
                                      "confirm_destructive": True}})
    assert r2.json()["status"] == "pending"  # destructive phir bhi confirm
    client.post("/api/permissions/revoke")
    client.post("/api/control/permission", json={"on": False})

def test_open_url_allowlist(client):
    from backend import desktop
    import pytest as _pt
    with _pt.raises(PermissionError):
        desktop.launch_url("https://evil.example.com/phish")
    with _pt.raises(PermissionError):
        desktop.launch_url("file:///etc/passwd")


def test_p0_destructive_hotkey_order_and_url_injection():
    from backend import control, desktop
    assert control.is_destructive("hotkey", {"keys": ["w", "ctrl"]})
    assert control.is_destructive("hotkey", {"keys": ["f4", "alt"]})
    assert control.is_destructive("hotkey", {"keys": ["ctrl", "shift", "w"]})
    import pytest as _pt
    with _pt.raises(PermissionError):
        desktop.launch_url("https://www.youtube.com/watch?v=x;calc.exe")
    with _pt.raises(PermissionError):
        desktop.launch_url("https://www.youtube.com/watch?v=x&&calc.exe")
    from backend.commands import parse_natural_command as P
    plan = P("excel band kar do")
    assert not any(s["action"] == "app_launch" for s in plan["steps"])


# --- Verified audit fixes ---
def test_audit_destructive_hotkeys():
    from backend import control
    for keys in (["ctrl", "w"], ["w", "ctrl"], ["CTRL", "Q"], ["q", "ctrl"],
                 ["alt", "f4"], ["f4", "alt"], ["ctrl", "shift", "w"]):
        assert control.is_destructive("hotkey", {"keys": keys}), keys
    assert not control.is_destructive("hotkey", {"keys": ["ctrl", "s"]})

def test_audit_invalid_app_rejected_before_approval():
    before = len(store.list_approvals(100))
    try:
        tools.request_tool("app_launch", {"app": "not_a_real_app"}); assert False
    except ValueError as e:
        assert "allowlist" in str(e)
    assert len(store.list_approvals(100)) == before

def test_audit_set_secret_concurrent_writes_keep_keys():
    import threading
    threads = [threading.Thread(target=store.set_secret,
                                 args=(f"audit_provider_{i}", f"value-{i}"))
               for i in range(20)]
    for t in threads: t.start()
    for t in threads: t.join()
    saved = store._load_secrets()
    assert all(saved.get(f"audit_provider_{i}") == f"value-{i}" for i in range(20))
    for i in range(20):
        store.set_secret(f"audit_provider_{i}", "")

def test_audit_chat_uses_saved_provider(client, monkeypatch):
    from backend import app as app_module
    seen = {}
    def fake_chat(message, preferred=None, model=None, history=None):
        seen["preferred"] = preferred
        return {"reply": "ok", "provider": preferred or "mock", "label": "Test",
                "model": "test", "mock": False, "errors": []}
    monkeypatch.setattr(app_module.providers, "chat", fake_chat)
    client.post("/api/settings", json={"provider": "groq"})
    r = client.post("/api/chat", json={"message": "salam"})
    assert r.status_code == 200 and seen["preferred"] == "groq"
    assert r.json()["agent_steps"] == []

def test_audit_app_import_does_not_recover_jobs():
    import subprocess
    code = ("from unittest.mock import patch\n"
            "with patch('backend.jobs.recover') as recover:\n"
            "    import backend.app\n"
            "    assert not recover.called\n")
    env = dict(os.environ)
    r = subprocess.run([sys.executable, "-c", code], capture_output=True,
                       text=True, env=env)
    assert r.returncode == 0, r.stderr

def test_audit_agents_do_not_fabricate_done(client):
    from backend import agents
    assert not hasattr(agents, "run_pipeline")
    assert all(a["status"] != "done" for a in client.get("/api/agents").json()["agents"])

def test_audit_windows_ram_logic(monkeypatch):
    import ctypes
    class FakeKernel32:
        @staticmethod
        def GlobalMemoryStatusEx(ptr):
            status = ctypes.cast(ptr, ctypes.POINTER(hardware._MemoryStatusEx)).contents
            assert status.dwLength == ctypes.sizeof(hardware._MemoryStatusEx)
            status.ullTotalPhys = 16_000_000_000
            return 1
    class FakeWindll:
        kernel32 = FakeKernel32()
    monkeypatch.setattr(hardware.ctypes, "windll", FakeWindll(), raising=False)
    assert hardware._windows_ram_gb() == 16.0

def test_audit_frontend_honest_tasks_and_hindi_wake():
    html = open("frontend/index.html", encoding="utf-8").read()
    assert "SENZO Design 1 UI check karo" not in html
    assert "recog.lang=VOICE[lang]||'en-US'" in html
    assert "console.error('Command parse fail:'" in html

# --- Second audit fixes ---
def test_audit2_launch_url_ampersand_query_allowed(monkeypatch):
    from backend import desktop
    opened = {}
    class FakeProc:
        pid = 4242
    monkeypatch.setattr(desktop, "_os_key", lambda: "linux")
    monkeypatch.setattr(desktop.shutil, "which", lambda _: "/usr/bin/xdg-open")
    monkeypatch.setattr(desktop.subprocess, "Popen",
                        lambda cmd, **kw: opened.update(cmd=cmd) or FakeProc())
    url = "https://www.youtube.com/watch?v=abc&t=10s"
    assert "khol diya" in desktop.launch_url(url)
    assert opened["cmd"] == ["xdg-open", url]  # argv, no shell: & safe hai
    import pytest as _pt
    for bad in ("https://www.youtube.com/watch?v=x;rm",
                "https://www.youtube.com/watch?v=x&&rm",
                "https://www.youtube.com/watch?v=$(rm)",
                "https://www.youtube.com/watch?v=x|rm",
                "javascript:alert(1)"):
        with _pt.raises(PermissionError):
            desktop.launch_url(bad)

def test_audit2_launch_file_sandbox():
    from backend import desktop
    import pytest as _pt
    for outside in ("/etc/passwd", os.path.expanduser("~/.bashrc"),
                    os.path.join(desktop.BASE, "backend", "app.py"),
                    os.path.join(desktop.BASE, "workspace_files", "..",
                                 "backend", "app.py")):
        with _pt.raises(PermissionError):
            desktop.launch_file(outside)

def test_audit2_cpu_cores_never_none(monkeypatch):
    monkeypatch.setattr(hardware.os, "cpu_count", lambda: None)
    cores = hardware.detect()["cpu_cores"]
    assert isinstance(cores, int) and cores >= 1

def test_audit2_window_action_os_aware(monkeypatch):
    from backend import control
    calls = []
    class FakePG:
        def hotkey(self, *keys): calls.append(("hotkey", keys))
        def press(self, key): calls.append(("press", key))
    monkeypatch.setattr(control.platform, "system", lambda: "Darwin")
    control._window_action(FakePG(), "minimize")
    control._window_action(FakePG(), "close")
    assert calls == [("hotkey", ("command", "m")),
                     ("hotkey", ("command", "w"))]
    calls.clear()
    monkeypatch.setattr(control.platform, "system", lambda: "Windows")
    control._window_action(FakePG(), "minimize")
    assert calls == [("hotkey", ("alt", "space")), ("press", "n")]
    monkeypatch.setattr(control.platform, "system", lambda: "Linux")
    monkeypatch.setattr(control.shutil, "which", lambda _: None)
    import pytest as _pt
    with _pt.raises(RuntimeError, match="wmctrl"):
        control._window_action(FakePG(), "minimize")

def test_audit2_consistent_history_source(client, monkeypatch):
    from backend import app as app_module
    store.clear_conversation()
    store.add_conversation("user", "server-history-marker")
    store.add_conversation("assistant", "server-reply-marker")
    seen = []
    def fake_chat(message, preferred=None, model=None, history=None):
        seen.append([h["content"] for h in (history or [])])
        return {"reply": "ok", "provider": "mock", "label": "Test",
                "model": "test", "mock": False, "errors": []}
    def fake_stream(message, preferred=None, model=None, history=None):
        seen.append([h["content"] for h in (history or [])])
        yield {"delta": "ok"}
        yield {"done": True, "provider": "mock", "mock": False}
    monkeypatch.setattr(app_module.providers, "chat", fake_chat)
    monkeypatch.setattr(app_module.providers, "chat_stream", fake_stream)
    fake_hist = [{"role": "user", "content": "client-fake-marker"}]
    assert client.post("/api/chat", json={"message": "one",
                       "history": fake_hist}).status_code == 200
    assert client.post("/api/agent/execute", json={"message": "two",
                       "history": fake_hist}).status_code == 200
    assert client.post("/api/chat/stream", json={"message": "three",
                       "history": fake_hist}).status_code == 200
    assert len(seen) == 3
    for hist in seen:
        assert "server-history-marker" in hist
        assert "client-fake-marker" not in hist
    store.clear_conversation()

def test_audit2_stream_failure_marks_error(client, monkeypatch):
    from backend import app as app_module
    store.clear_conversation()
    def failing_stream(message, preferred=None, model=None, history=None):
        yield {"delta": "partial jawab"}
        raise RuntimeError("provider gir gaya")
    monkeypatch.setattr(app_module.providers, "chat_stream", failing_stream)
    r = client.post("/api/chat/stream", json={"message": "stream test"})
    assert r.status_code == 200 and "Stream fail" in r.text
    conv = store.list_conversation(10)
    assert any("[Stream interrupted: RuntimeError]" in c["content"]
               for c in conv)
    assert any(a["event"] == "chat_stream_failed"
               for a in store.list_audit())
    store.clear_conversation()
