"""Universal provider gateway. OpenAI-compatible for most, native for Anthropic.
Labels are honest: Free Local / Free Quota / Paid. Fallback chain configurable."""
import json, os, urllib.request, urllib.error
from . import store

PROVIDERS = {
    "ollama":     {"label": "Free Local", "base": "http://localhost:11434/v1", "model": "llama3.1:8b", "needs_key": False},
    "lmstudio":   {"label": "Free Local", "base": "http://localhost:1234/v1", "model": "local-model", "needs_key": False},
    "groq":       {"label": "Free Quota", "base": "https://api.groq.com/openai/v1", "model": "llama-3.3-70b-versatile", "needs_key": True},
    "openrouter": {"label": "Free Quota", "base": "https://openrouter.ai/api/v1", "model": "meta-llama/llama-3.3-70b-instruct:free", "needs_key": True},
    "gemini":     {"label": "Free Quota", "base": "https://generativelanguage.googleapis.com/v1beta/openai", "model": "gemini-flash-lite-latest", "needs_key": True},
    "openai":     {"label": "Paid", "base": "https://api.openai.com/v1", "model": "gpt-4o-mini", "needs_key": True},
    "xai":        {"label": "Paid", "base": "https://api.x.ai/v1", "model": "grok-3-mini", "needs_key": True},
    "anthropic":  {"label": "Paid", "base": "https://api.anthropic.com/v1", "model": "claude-sonnet-4-5", "needs_key": True, "native": "anthropic"},
}

def env_base(name):
    return os.environ.get(f"{name.upper()}_BASE_URL", PROVIDERS[name]["base"])

def env_model(name):
    return store.get_setting("model_"+name) or os.environ.get(f"{name.upper()}_MODEL", PROVIDERS[name]["model"])
def set_model(name,model):
    if name not in PROVIDERS: raise ValueError("Unknown provider")
    model=(model or "").strip()[:120]
    store.set_setting("model_"+name,model); store.audit("model_switched",f"{name}={model or 'default'}")
    return {"provider":name,"model":env_model(name)}

def status():
    out = []
    for name, p in PROVIDERS.items():
        key = store.get_secret(name)
        out.append({"name": name, "label": p["label"], "model": env_model(name),
                    "base_url": env_base(name), "needs_key": p["needs_key"],
                    "configured": bool(key) or not p["needs_key"],
                    "key_masked": ("••••" + key[-4:]) if key else None})
    return out

def fallback_chain(preferred=None):
    raw = os.environ.get("SENZO_FALLBACK", "groq,gemini,openrouter,ollama,lmstudio,openai,xai,anthropic")
    chain = [x.strip() for x in raw.split(",") if x.strip() in PROVIDERS]
    if preferred in PROVIDERS:
        chain = [preferred] + [c for c in chain if c != preferred]
    return chain

def _post(url, payload, headers, timeout=12):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def call_provider(name, message, model=None, history=None):
    p, key = PROVIDERS[name], store.get_secret(name)
    if p["needs_key"] and not key:
        raise RuntimeError(f"{name}: API key nahi hai")
    model = model or env_model(name)
    if p.get("native") == "anthropic":
        data = _post(env_base(name) + "/messages",
                     {"model": model, "max_tokens": 1024,
                      "system": "You are SENZO, Mohsin's fast personal desktop agent. Reply in the user's language, short and clear." + _memory_ctx(message),
                      "messages": (history or [])+[{"role": "user", "content": message}]},
                     {"x-api-key": key, "anthropic-version": "2023-06-01"})
        return "".join(b.get("text", "") for b in data.get("content", []))
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    data = _post(env_base(name) + "/chat/completions",
                 {"model": model, "messages": [
                     {"role": "system", "content": "You are SENZO, Mohsin's fast personal desktop agent. Reply in the user's language (English, Urdu or Roman Urdu), short, clear and direct. Never claim an action succeeded unless a tool result says so."+_memory_ctx(message)}]
                     +(history or [])+[{"role": "user", "content": message}]}, headers)
    return data["choices"][0]["message"]["content"]

def _memory_ctx(message=""):
    try:
        m=store.relevant_memory(message,5)
        return (" Relevant saved memory about the user: "
                +"; ".join(x["text"] for x in m)) if m else ""
    except Exception: return ""
def chat(message, preferred=None, model=None, history=None):
    """Try fallback chain; if nothing configured/reachable, clearly-labelled mock echo."""
    errors = []
    for name in fallback_chain(preferred):
        p = PROVIDERS[name]
        if p["needs_key"] and not store.get_secret(name):
            continue
        try:
            reply = call_provider(name, message, model if name == preferred else None, history)
            store.audit("chat", f"provider={name} label={p['label']}")
            return {"reply": reply, "provider": name, "label": p["label"],
                    "model": (model if name == preferred and model else env_model(name)),
                    "mock": False, "errors": errors}
        except Exception as e:  # noqa: BLE001 - fallback is the point
            errors.append(f"{name}: {e or type(e).__name__}")
            store.audit("provider_failed", f"{name}: {str(e or type(e).__name__).replace(chr(60),chr(40)).replace(chr(62),chr(41))}")
    store.audit("chat_mock", "no provider available")
    return {"reply": ("[MOCK / DEMO MODE — koi asal AI provider connected nahi hai] "
                      f"Tum ne kaha: \"{message}\". Asal jawab ke liye Providers panel mein API key daalo "
                      "ya Ollama/LM Studio local chala kar rakho."),
            "provider": "mock", "label": "Mock (demo)", "model": "echo", "mock": True, "errors": errors}


def validate_provider(name, timeout=8):
    """Endpoint + key check. Bina key ke cloud par needs_key, local par reachable check."""
    if name not in PROVIDERS:
        raise ValueError(f"Unknown provider: {name}")
    p, key = PROVIDERS[name], store.get_secret(name)
    base = env_base(name).rstrip("/")
    if p["needs_key"] and not key:
        return {"provider": name, "label": p["label"], "status": "needs_key", "model": env_model(name),
                "detail": "API key nahi hai — UI ya .env mein daalo.", "base_url": base}
    url = base + ("/models" if p.get("native") != "anthropic" else "/models")
    headers = {}
    if p.get("native") == "anthropic":
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    elif key:
        headers = {"Authorization": f"Bearer {key}"}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(200000).decode(errors="replace")
            models = []
            try:
                models = [m.get("id") for m in json.loads(body).get("data", []) if m.get("id")]
            except Exception:
                pass
            model = env_model(name)
            # Gemini ids may come as "models/<id>"; normalize before comparing.
            normalized = {str(m).removeprefix("models/") for m in models}
            model_available = (model in normalized) if models else None
            status = "ok" if model_available is not False else "model_unavailable"
            store.audit("provider_validated", f"{name} {status} model={model}")
            return {"provider": name, "label": p["label"], "status": status, "model": model,
                    "model_available": model_available,
                    "detail": (f"Default model {model} available hai." if model_available
                               else f"Key/endpoint ok hai lekin default model {model} models list mein nahi mila — {name.upper()}_MODEL badal kar dekho."
                               if model_available is False else "Endpoint ok hai; models list khaali thi, model confirm nahi hua."),
                    "http": r.status, "models_sample": models[:20], "base_url": base}
    except urllib.error.HTTPError as e:
        status = "invalid_key" if e.code in (401, 403) else "http_error"
        return {"provider": name, "label": p["label"], "status": status, "http": e.code, "model": env_model(name),
                "detail": f"Endpoint jawab de raha hai lekin HTTP {e.code} — key check karo.", "base_url": base}
    except Exception as e:
        return {"provider": name, "label": p["label"], "status": "unreachable",
                "detail": f"Endpoint tak nahi pahuncha: {e or type(e).__name__}. "
                          + ("Local app (Ollama/LM Studio) chal raha hai?" if not p["needs_key"] else "Internet check karo."),
                "base_url": base}

def chat_stream(message, preferred=None, model=None, history=None):
    """Real SSE streaming for OpenAI-compatible providers.
    Yields dicts {delta} then {done, provider, mock}. Falls back honestly."""
    for name in fallback_chain(preferred):
        p, key = PROVIDERS[name], store.get_secret(name)
        if p["needs_key"] and not key:
            continue
        if p.get("native") == "anthropic":
            continue  # native streaming alag hai; non-stream fallback neeche
        payload = {"model": model or env_model(name), "stream": True,
                   "messages": [{"role": "system", "content":
                       "You are SENZO, Mohsin's fast personal desktop agent. "
                       "Reply in the user's language, short and clear."
                       + _memory_ctx(message)}]
                   + (history or []) + [{"role": "user", "content": message}]}
        headers = {"Content-Type": "application/json",
                   **({"Authorization": f"Bearer {key}"} if key else {})}
        req = urllib.request.Request(env_base(name) + "/chat/completions",
                                     data=json.dumps(payload).encode(),
                                     headers=headers)
        try:
            got = False
            with urllib.request.urlopen(req, timeout=60) as r:
                for raw in r:
                    line = raw.decode(errors="replace").strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        delta = json.loads(data)["choices"][0]["delta"].get("content", "")
                    except Exception:
                        continue
                    if delta:
                        got = True
                        yield {"delta": delta}
            if got:
                store.audit("chat_stream", f"provider={name}")
                yield {"done": True, "provider": name, "label": p["label"],
                       "model": model or env_model(name), "mock": False}
                return
        except Exception as e:
            store.audit("provider_failed", f"{name} stream: {type(e).__name__}")
            continue
    result = chat(message, preferred, model, history)
    yield {"delta": result["reply"]}
    yield {"done": True, "provider": result["provider"],
           "label": result["label"], "model": result["model"],
           "mock": result["mock"]}
