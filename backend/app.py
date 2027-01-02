"""SENZO Phase 2 MVP — FastAPI backend, local only (127.0.0.1)."""
import os, sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import AliasChoices, BaseModel, Field
from . import agents, commands, control, desktop, github_api, hardware, jobs, providers, registry, store, tools
import time as _time
_START=_time.time()

# tiny .env loader (no extra dependency)
_env = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(_env):
    for line in open(_env, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip())

@asynccontextmanager
async def lifespan(_app):
    jobs.recover()
    yield

app = FastAPI(title="SENZO AI", version="0.5.0", lifespan=lifespan)
@app.middleware("http")
async def _sec_headers(req, call_next):
    # CSRF / DNS-rebinding guard: mutating requests sirf apni local page se.
    if req.method in ("POST", "PUT", "DELETE", "PATCH"):
        from urllib.parse import urlparse as _up
        origin = req.headers.get("origin", "")
        host = (req.headers.get("host", "") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost", "testserver", ""):
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Host allowed nahi."}, status_code=403)
        if origin and _up(origin).hostname not in ("127.0.0.1", "localhost"):
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Origin allowed nahi."}, status_code=403)
    r = await call_next(req)
    r.headers["X-Content-Type-Options"]="nosniff"; r.headers["X-Frame-Options"]="DENY"
    r.headers["Referrer-Policy"]="no-referrer"; r.headers["Cache-Control"]="no-store"
    return r
FRONTEND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "index.html")

class ChatIn(BaseModel):
    message: str
    provider: str | None = None
    model: str | None = None
    history: list = []

class KeyIn(BaseModel):
    provider: str
    key: str = ""

class ToolIn(BaseModel):
    tool: str
    params: dict = {}

class DecideIn(BaseModel):
    approve: bool

@app.get("/")
def home():
    return FileResponse(FRONTEND)

@app.get("/api/health")
def health():
    return {"status": "ok", "app": "SENZO", "phase": "4",
            "emergency_stop": store.emergency_stopped(),
            "session_agreed": store.session_agreed()}

@app.get("/api/hardware")
def hw():
    return hardware.detect()

@app.get("/api/providers")
def provs():
    return {"providers": providers.status(), "fallback_chain": providers.fallback_chain()}

@app.post("/api/providers/key")
def set_key(body: KeyIn):
    if body.provider not in providers.PROVIDERS:
        raise HTTPException(400, "Unknown provider")
    store.set_secret(body.provider, body.key.strip())
    return {"ok": True, "provider": body.provider, "configured": bool(body.key.strip())}

def _preferred_provider(provider):
    return provider or store.get_setting("provider", "") or None

def _chat_history(body, exclude_current=False):
    """Teeno chat endpoints ka ek hi history source: server-side conversation.
    body.history sirf tab fallback hai jab server par kuch saved na ho."""
    rows = store.list_conversation(20)
    if exclude_current and rows:
        rows = rows[:-1]  # current user message pehle hi save ho chuka hai
    hist = [{"role": h["role"], "content": h["content"]} for h in rows
            if h.get("role") in ("user", "assistant") and h.get("content")]
    if not hist and getattr(body, "history", None):
        hist = [{"role": h.get("role"),
                 "content": str(h.get("content", ""))[:2000]}
                for h in body.history[-10:]
                if isinstance(h, dict) and h.get("role") in ("user", "assistant")
                and h.get("content")]
    return hist

@app.post("/api/chat")
def chat(body: ChatIn):
    if not body.message.strip():
        raise HTTPException(400, "Message khaali hai.")
    if store.emergency_stopped():
        raise HTTPException(423, "Emergency stop ON hai.")
    hist = _chat_history(body)
    result = providers.chat(body.message, _preferred_provider(body.provider), body.model, hist)
    store.add_conversation("user", body.message)
    store.add_conversation("assistant", result["reply"])
    store.add_task("chat", body.message, "done" if not result["mock"] else "mock", result["reply"])
    return {**result, "agent_steps": []}

@app.get("/api/agents")
def agent_monitor():
    return {"agents": agents.monitor()}

@app.post("/api/tools/request")
def tool_request(body: ToolIn):
    try:
        r = tools.request_result(body.tool, body.params)
    except Exception as e:
        raise HTTPException(400, str(e))
    r["note"] = ("Session agree ON hai, kaam ho gaya." if r["status"] == "executed"
                 else "Destructive kaam hai, confirm/approve karo."
                 if r["destructive"] else
                 "Approval ke baghair kuch execute nahi hoga.")
    return r

class AgreeIn(BaseModel):
    agree: bool

@app.get("/api/session/agree")
def session_agree_status():
    return {"session_agreed": store.session_agreed(),
            "emergency_stop": store.emergency_stopped(),
            "note": "Ek dafa agree karo, is session mein commands bina "
                    "approval chalengay. Destructive kaam phir bhi confirm "
                    "hoga. Emergency stop ya server restart par agree khatam."}

@app.post("/api/session/agree")
def session_agree_set(body: AgreeIn):
    if body.agree and store.emergency_stopped():
        raise HTTPException(423, "Emergency stop ON hai, pehle Resume karo.")
    return {"session_agreed": store.set_session_agree(body.agree),
            "emergency_stop": store.emergency_stopped()}

class CommandIn(BaseModel):
    message: str = Field(validation_alias=AliasChoices("message", "text"))

@app.post("/api/commands/request")
def command_request(body: CommandIn):
    """Natural command, maslan 'Excel kholo phir usme Mohsin likho'.
    Parse ho jaye to ek hi approval banta hai poore multi-step plan ke liye.
    Parse na ho to {matched: false} — frontend normal chat bhejta hai."""
    plan = commands.parse_natural_command(body.message)
    if not plan:
        return {"matched": False}
    if plan.get("needs_text"):
        return {"matched": True, "needs_text": True, "summary": plan["summary"]}
    if plan.get("needs_control") and not control.permission():
        return {"matched": True, "needs_permission": True, "summary": plan["summary"],
                "detail": "Is kaam ke liye pehle Workflows mein Control "
                          "permission ON karo, phir yehi command dobara bolo."}
    try:
        r = tools.request_result("natural_workflow",
                                 {"steps": plan["steps"], "summary": plan["summary"]})
    except Exception as e:
        raise HTTPException(400, str(e))
    return {"matched": True, **r,
            "summary": plan["summary"], "mode": control.status()["mode"],
            "note": ("Session agree ON hai, steps chal gaye." if r["status"] == "executed"
                     else "Destructive step hai, Approve dabao tab chalega."
                     if r["destructive"] else
                     "Approve dabane par steps ek ke baad ek chalengay.")}

@app.post("/api/tools/decide/{aid}")
def tool_decide(aid: int, body: DecideIn):
    try:
        return tools.decide(aid, body.approve)
    except KeyError:
        raise HTTPException(404, "Approval nahi mila")
    except Exception as e:
        raise HTTPException(400, str(e))

@app.get("/api/approvals")
def approvals():
    return {"approvals": store.list_approvals()}

@app.post("/api/emergency-stop")
def estop():
    store.set_emergency_stop(True)
    return {"emergency_stop": True, "session_agreed": False}

@app.post("/api/emergency-resume")
def eresume():
    store.set_emergency_stop(False)
    return {"emergency_stop": False}

@app.get("/api/audit")
def audit():
    return {"audit": store.list_audit()}

@app.get("/api/tasks")
def tasks():
    return {"tasks": store.list_tasks()}


class ScreenPermIn(BaseModel):
    on: bool = Field(validation_alias=AliasChoices("on", "enabled"))

class VoiceIn(BaseModel):
    text: str

@app.post("/api/providers/{name}/validate")
def validate(name: str):
    try:
        return providers.validate_provider(name)
    except ValueError as e:
        raise HTTPException(400, str(e))

@app.get("/api/desktop/apps")
def desktop_apps():
    return {"apps": desktop.list_apps(), "note": "Launch approval ke baad hota hai: POST /api/tools/request {tool:app_launch, params:{app:chrome}}"}

@app.get("/api/screen/permission")
def screen_perm():
    return {"screen_permission": desktop.screen_permission()}

@app.post("/api/screen/permission")
def screen_perm_set(body: ScreenPermIn):
    return {"screen_permission": desktop.set_screen_permission(body.on)}

@app.post("/api/screen/capture")
def screen_capture():
    try:
        return desktop.capture_screen()
    except PermissionError as e:
        raise HTTPException(403, str(e))
    except RuntimeError as e:
        raise HTTPException(503, str(e))

@app.get("/api/voice/status")
def voice_status():
    return desktop.voice_status()

@app.post("/api/voice/transcript")
def voice_transcript(body: VoiceIn):
    """Browser STT se aaya transcript -> wahi chat pipeline, jawab TTS ke liye wapas."""
    return chat(ChatIn(message=body.text))

@app.post("/api/voice/speak")
def voice_speak(body: VoiceIn):
    """Backend TTS hook: abhi browser speechSynthesis bolta hai; Piper baad mein yahan lagega."""
    store.audit("voice_speak", body.text[:120])
    return {"speak": body.text, "engine": "browser-speechSynthesis",
            "note": "Local Piper TTS optional hai, desktop/README dekho."}


class SettingsIn(BaseModel):
    language: str | None = None
    setup_done: bool | None = None
    provider: str | None = None

@app.get("/api/settings")
def get_settings():
    return {"language": store.get_setting("language", "en"),
            "setup_done": store.get_setting("setup_done", "0") == "1",
            "provider": store.get_setting("provider", "")}

@app.post("/api/settings")
def set_settings(body: SettingsIn):
    if body.language is not None:
        if body.language not in ("en", "ur", "hi", "hinglish"):
            raise HTTPException(400, "Language en, ur, hi ya hinglish ho sakti hai.")
        store.set_setting("language", body.language)
        store.audit("language_changed", body.language)
    if body.setup_done is not None:
        store.set_setting("setup_done", "1" if body.setup_done else "0")
        store.audit("setup_wizard", "done" if body.setup_done else "reset")
    if body.provider is not None:
        if body.provider and body.provider not in providers.PROVIDERS:
            raise HTTPException(400, "Unknown provider")
        store.set_setting("provider", body.provider)
    return get_settings()


# --- Phase 4 computer control ---
class ControlPermIn(BaseModel):
    on: bool = Field(validation_alias=AliasChoices("on", "enabled"))

class ControlIn(BaseModel):
    action: str
    params: dict = {}

@app.get("/api/control/status")
def control_status():
    return control.status()

@app.post("/api/control/permission")
def control_perm_set(body: ControlPermIn):
    return {"control_permission": control.set_permission(body.on), **control.status()}

@app.post("/api/control/request")
def control_request(body: ControlIn):
    """Approval gate: yahan sirf request banti hai, execute approval ke baad."""
    try:
        r = tools.request_result("control_" + body.action, body.params)
    except Exception as e:
        raise HTTPException(400, str(e))
    return {**r, "mode": control.status()["mode"],
            "note": ("Session agree ON hai, kaam ho gaya." if r["status"] == "executed"
                     else "Destructive kaam hai, confirm/approve karo."
                     if r["destructive"] else
                     "Approval ke baghair kuch execute nahi hoga.")}

# --- Final directive: registry, background jobs, orb, wake, performance ---
class JobIn(BaseModel):
    title: str = Field(validation_alias=AliasChoices("title", "goal"))
class ToolEnableIn(BaseModel):
    tool: str
    on: bool = Field(validation_alias=AliasChoices("on", "enabled"))
@app.get("/api/tools/registry")
def tools_registry():
    return {"tools": registry.listing(), "levels": {"1":"low: auto jab permission ON","2":"controlled: approval/session-agree","3":"high: har dafa confirm"}}
@app.post("/api/tools/enable")
def tools_enable(body: ToolEnableIn):
    try: return {"tools": registry.set_enabled(body.tool, body.on)}
    except ValueError as e: raise HTTPException(400, str(e))
@app.post("/api/jobs")
def job_start(body: JobIn):
    if not body.title.strip(): raise HTTPException(400,"Task khaali hai")
    try: return {"job": jobs.start(body.title.strip())}
    except PermissionError as e: raise HTTPException(423,str(e))
@app.get("/api/jobs")
def job_list(): return {"jobs": store.list_jobs()}
@app.post("/api/jobs/{jid}/cancel")
def job_cancel(jid:int):
    try: return {"job": jobs.cancel(jid)}
    except KeyError: raise HTTPException(404,"Job nahi mila")
@app.get("/api/orb/state")
def orb_state():
    js=store.list_jobs(5); running=any(j["status"]=="running" for j in js)
    return {"state":"error" if store.emergency_stopped() else "executing" if running else "idle",
            "emergency_stop":store.emergency_stopped(),"session_agreed":store.session_agreed(),"jobs":js}
@app.post("/api/voice/wake")
def voice_wake(body: VoiceIn):
    t=body.text.strip(); low=t.lower()
    for w in ("senzo","سینزو","सेन्ज़ो"):
        if w in low:
            cmd=t[low.index(w)+len(w):].strip(" ,:;-")
            return {"wake":True,"command":cmd,"note":"Wake mila. Command ho to chalao, warna listening shuru karo (push-to-talk fallback mic button hai)."}
    return {"wake":False,"command":"","note":"Wake word nahi mila"}
@app.get("/api/perf")
def perf():
    rss=None
    try:
        import resource
        maxrss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss = round(maxrss / (1024 * 1024) if sys.platform == "darwin" else maxrss / 1024, 1)
    except Exception: pass
    return {"uptime_s":round(_time.time()-_START,1),"rss_mb":rss,"note":"Idle orb animation CSS GPU transform/opacity, reduced-motion supported"}

class MemoryIn(BaseModel):
    text: str = ""
@app.get("/api/memory")
def memory_list(): return {"memory": store.list_memory()}
@app.post("/api/memory")
def memory_add(body: MemoryIn):
    try: mid=store.add_memory(body.text)
    except ValueError as e: raise HTTPException(400,str(e))
    store.audit("memory_added",body.text[:120]); return {"ok":True,"id":mid,"memory":store.list_memory()}
@app.delete("/api/memory/{mid}")
def memory_del(mid:int): return {"ok":store.delete_memory(mid),"memory":store.list_memory()}
@app.post("/api/memory/clear")
def memory_clear(): return {"ok":True,"cleared":store.clear_memory()}
class ModelIn(BaseModel):
    provider: str; model: str = ""
@app.post("/api/providers/model")
def provider_model(body: ModelIn):
    try: return providers.set_model(body.provider, body.model)
    except ValueError as e: raise HTTPException(400,str(e))
@app.get("/api/github/status")
def gh_status(): return github_api.status()
@app.get("/api/github/repo")
def gh_repo(repo: str):
    try: return github_api.repo(repo)
    except ValueError as e: raise HTTPException(400,str(e))
@app.get("/api/github/search")
def gh_search(q: str):
    try: return github_api.search(q)
    except ValueError as e: raise HTTPException(400,str(e))
@app.post("/api/github/token")
def gh_token(body: KeyIn):
    store.set_secret("github", body.key.strip()); return {"ok":True,"configured":bool(body.key.strip())}

# --- JARVIS upgrade endpoints ---
from fastapi.responses import StreamingResponse
import json as _json

@app.post("/api/agent/execute")
def agent_execute(body: ChatIn):
    """Ek hi darwaza: command ho to plan+permission+execute+verify,
    warna memory-aware chat. Conversation hamesha persist hoti hai."""
    msg = body.message.strip()
    if not msg:
        raise HTTPException(400, "Message khaali hai.")
    if store.emergency_stopped():
        raise HTTPException(423, "Emergency stop ON hai.")
    store.add_conversation("user", msg)
    plan = commands.parse_natural_command(msg)
    if plan and not plan.get("needs_text"):
        if plan.get("needs_control") and not control.permission():
            reply = (plan["summary"] + "\nControl permission OFF hai. "
                     "Workflows mein ON karo, phir yehi command dobara bolo.")
            store.add_conversation("assistant", reply)
            return {"kind": "needs_permission", "reply": reply,
                    "plan": plan["summary"], "mock": False}
        try:
            r = tools.request_result(
                "natural_workflow",
                {"steps": plan["steps"], "summary": plan["summary"]})
        except Exception as e:
            raise HTTPException(400, str(e))
        if r["status"] == "executed":
            reply = "Ho gaya. " + plan["summary"] + "\n" + (r["result"] or "")
        elif r["status"] == "failed":
            reply = "Kaam nahi hua. " + plan["summary"] + "\nWajah: " + (r["result"] or "")
        else:
            reply = ("Plan tayyar hai: " + plan["summary"] +
                     "\nEk dafa Yes/Approve karo, poora kaam bina dobara "
                     "poochay chalega.")
        store.add_conversation("assistant", reply)
        return {"kind": "command", "reply": reply, "plan": plan["summary"],
                "intent": plan.get("intent"), "mock": False, **r}
    if plan and plan.get("needs_text"):
        store.add_conversation("assistant", plan["summary"])
        return {"kind": "needs_text", "reply": plan["summary"], "mock": False}
    hist = _chat_history(body, exclude_current=True)
    result = providers.chat(msg, _preferred_provider(body.provider), body.model, hist)
    store.add_conversation("assistant", result["reply"])
    store.add_task("chat", msg, "done" if not result["mock"] else "mock",
                   result["reply"])
    return {"kind": "chat", **result}

@app.get("/api/conversation")
def conversation_list(limit: int = 50):
    return {"conversation": store.list_conversation(min(limit, 200))}

@app.post("/api/conversation/clear")
def conversation_clear():
    return {"ok": True, "cleared": store.clear_conversation()}

@app.get("/api/memory/search")
def memory_search(q: str = ""):
    return {"memory": store.search_memory(q, 20)}

class MemoryUpdateIn(BaseModel):
    text: str

@app.put("/api/memory/{mid}")
def memory_update(mid: int, body: MemoryUpdateIn):
    try:
        ok = store.update_memory(mid, body.text)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not ok:
        raise HTTPException(404, "Memory nahi mili")
    store.audit("memory_updated", f"#{mid}")
    return {"ok": True, "memory": store.list_memory()}

class VoiceSettingsIn(BaseModel):
    voice_name: str | None = None
    rate: float | None = None
    pitch: float | None = None
    speak: bool | None = None
    continuous: bool | None = None
    wake: bool | None = None

@app.get("/api/voice/settings")
def voice_settings_get():
    return {
        "voice_name": store.get_setting("voice_name", ""),
        "rate": float(store.get_setting("voice_rate", "0.95")),
        "pitch": float(store.get_setting("voice_pitch", "0.8")),
        "speak": store.get_setting("voice_speak", "1") == "1",
        "continuous": store.get_setting("voice_continuous", "0") == "1",
        "wake": store.get_setting("voice_wake", "0") == "1",
        "preset": "deep cinematic (pitch 0.8, rate 0.95) — asal awaz browser/OS voices par hai",
    }

@app.post("/api/voice/settings")
def voice_settings_set(body: VoiceSettingsIn):
    if body.voice_name is not None:
        store.set_setting("voice_name", body.voice_name[:120])
    if body.rate is not None:
        store.set_setting("voice_rate", str(max(0.5, min(2.0, body.rate))))
    if body.pitch is not None:
        store.set_setting("voice_pitch", str(max(0.0, min(2.0, body.pitch))))
    if body.speak is not None:
        store.set_setting("voice_speak", "1" if body.speak else "0")
    if body.continuous is not None:
        store.set_setting("voice_continuous", "1" if body.continuous else "0")
    if body.wake is not None:
        store.set_setting("voice_wake", "1" if body.wake else "0")
    store.audit("voice_settings_updated", "")
    return voice_settings_get()

class ScopeIn(BaseModel):
    scope: str

@app.get("/api/permissions")
def permissions_list():
    return {"session_agreed": store.session_agreed(),
            "scopes": store.permission_scopes(),
            "note": "Scope grant = is session mein us tool ke liye dobara "
                    "nahi poochay ga. Destructive phir bhi har dafa confirm."}

@app.post("/api/permissions/grant")
def permissions_grant(body: ScopeIn):
    allowed = {"app_launch", "file_write", "file_read", "terminal",
               "natural_workflow"}
    if body.scope not in allowed and not body.scope.startswith("control_"):
        raise HTTPException(400, f"Scope allowed nahi: {body.scope}")
    return {"scopes": store.grant_scope(body.scope)}

@app.post("/api/permissions/revoke")
def permissions_revoke():
    return {"scopes": store.revoke_scopes()}

@app.post("/api/chat/stream")
def chat_stream_ep(body: ChatIn):
    if not body.message.strip():
        raise HTTPException(400, "Message khaali hai.")
    if store.emergency_stopped():
        raise HTTPException(423, "Emergency stop ON hai.")
    store.add_conversation("user", body.message.strip())
    hist = _chat_history(body, exclude_current=True)
    def gen():
        full = ""
        try:
            for chunk in providers.chat_stream(body.message, _preferred_provider(body.provider),
                                               body.model, hist):
                if chunk.get("error"):
                    raise RuntimeError(str(chunk["error"]))
                if chunk.get("delta"):
                    full += chunk["delta"]
                yield "data: " + _json.dumps(chunk) + "\n\n"
        except Exception as e:
            # Stream beech mein fail: truncated jawab chup chaap save nahi hoga,
            # error mark + audit hoga taake history jhooti complete na lage.
            store.audit("chat_stream_failed", f"{type(e).__name__}: {e}")
            if full:
                store.add_conversation(
                    "assistant",
                    full + f"\n[Stream interrupted: {type(e).__name__}]")
            yield "data: " + _json.dumps(
                {"error": f"Stream fail ho gaya: {e}", "done": True}) + "\n\n"
            return
        if full:
            store.add_conversation("assistant", full)
    return StreamingResponse(gen(), media_type="text/event-stream")
