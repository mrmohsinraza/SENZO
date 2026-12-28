"""SENZO Phase 2 MVP — FastAPI backend, local only (127.0.0.1)."""
import os
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import AliasChoices, BaseModel, Field
from . import agents, commands, control, desktop, github_api, hardware, jobs, providers, registry, store, tools
import time as _time
_START=_time.time()
jobs.recover()

# tiny .env loader (no extra dependency)
_env = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(_env):
    for line in open(_env, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip())

app = FastAPI(title="SENZO AI", version="0.5.0")
@app.middleware("http")
async def _sec_headers(req, call_next):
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

@app.post("/api/chat")
def chat(body: ChatIn):
    if not body.message.strip():
        raise HTTPException(400, "Message khaali hai.")
    if store.emergency_stopped():
        raise HTTPException(423, "Emergency stop ON hai.")
    agents.set_state("architect", "working", body.message)
    hist=[{"role":h.get("role"),"content":str(h.get("content",""))[:2000]} for h in body.history[-10:]
          if isinstance(h,dict) and h.get("role") in ("user","assistant") and h.get("content")]
    result = providers.chat(body.message, body.provider, body.model, hist)
    steps = agents.run_pipeline(body.message)
    store.add_task("chat", body.message, "done" if not result["mock"] else "mock", result["reply"])
    return {**result, "agent_steps": steps}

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
        import resource; rss=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)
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
