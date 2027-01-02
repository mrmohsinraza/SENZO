"""SQLite audit log, tasks, approvals, settings. Secrets in chmod-600 JSON, never returned."""
import json, os, sqlite3, threading, time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("SENZO_DATA_DIR", os.path.join(BASE, "data"))
os.makedirs(DATA, exist_ok=True)
DB = os.path.join(DATA, "senzo.db")
SECRETS = os.path.join(DATA, "secrets.json")
_lock = threading.Lock()
_secrets_lock = threading.Lock()
_permission_scopes = set()
_session_agreed = False  # one-time agree: sirf is server session ke liye, restart par khatam

def _db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts REAL, event TEXT, detail TEXT);
    CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, ts REAL, kind TEXT, title TEXT, status TEXT, result TEXT);
    CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY, ts REAL, tool TEXT, params TEXT, status TEXT, result TEXT);
    CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
    CREATE TABLE IF NOT EXISTS memory(id INTEGER PRIMARY KEY, ts REAL, text TEXT);
    CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, ts REAL, title TEXT, status TEXT, step INTEGER, total INTEGER, result TEXT, cancel INTEGER DEFAULT 0);
    """)
    return c

def audit(event, detail=""):
    with _lock, _db() as c:
        c.execute("INSERT INTO audit(ts,event,detail) VALUES(?,?,?)", (time.time(), event, str(detail)[:2000]))

def list_audit(limit=50):
    with _db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM audit ORDER BY id DESC LIMIT ?", (limit,))]

def add_task(kind, title, status, result=""):
    with _lock, _db() as c:
        cur = c.execute("INSERT INTO tasks(ts,kind,title,status,result) VALUES(?,?,?,?,?)",
                        (time.time(), kind, title[:300], status, str(result)[:4000]))
        return cur.lastrowid

def list_tasks(limit=50):
    with _db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM tasks ORDER BY id DESC LIMIT ?", (limit,))]

def create_approval(tool, params):
    with _lock, _db() as c:
        cur = c.execute("INSERT INTO approvals(ts,tool,params,status) VALUES(?,?,?,'pending')",
                        (time.time(), tool, json.dumps(params)))
        return cur.lastrowid

def get_approval(aid):
    with _db() as c:
        r = c.execute("SELECT * FROM approvals WHERE id=?", (aid,)).fetchone()
        return dict(r) if r else None

def set_approval(aid, status, result=""):
    with _lock, _db() as c:
        c.execute("UPDATE approvals SET status=?, result=? WHERE id=?", (status, str(result)[:4000], aid))

def list_approvals(limit=50):
    with _db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM approvals ORDER BY id DESC LIMIT ?", (limit,))]

def get_setting(k, default=None):
    with _db() as c:
        r = c.execute("SELECT v FROM settings WHERE k=?", (k,)).fetchone()
        return r["v"] if r else default

def set_setting(k, v):
    with _lock, _db() as c:
        c.execute("INSERT OR REPLACE INTO settings(k,v) VALUES(?,?)", (k, str(v)))

def emergency_stopped():
    return get_setting("emergency_stop", "0") == "1"

def set_emergency_stop(on):
    if on:
        set_session_agree(False)  # emergency stop session agree bhi khatam kar deta hai
        _permission_scopes.clear()
    set_setting("emergency_stop", "1" if on else "0")
    audit("emergency_stop", "ON" if on else "OFF (resumed)")

def session_agreed():
    return _session_agreed and not emergency_stopped()

def set_session_agree(on):
    global _session_agreed
    _session_agreed = bool(on)
    audit("session_agree", "ON (ek dafa agree, is session mein approval nahi lagega; "
          "destructive phir bhi confirm hoga)" if on else "OFF")
    return _session_agreed

# --- secrets (API keys): stored locally, masked, never sent back ---
def _load_secrets():
    try:
        with open(SECRETS) as f: return json.load(f)
    except Exception:
        return {}

def set_secret(provider, key):
    with _secrets_lock:
        s = _load_secrets()
        if key: s[provider] = key
        else: s.pop(provider, None)
        tmp = SECRETS + ".tmp"
        with open(tmp, "w") as f: json.dump(s, f)
        try: os.chmod(tmp, 0o600)
        except Exception: pass
        os.replace(tmp, SECRETS)
    audit("provider_key_updated", provider)

def get_secret(provider):
    return _load_secrets().get(provider) or os.environ.get(f"{provider.upper()}_API_KEY", "")

def create_job(title,total=4):
    with _lock,_db() as c:
        cur=c.execute("INSERT INTO jobs(ts,title,status,step,total,result) VALUES(?,?,?,?,?,?)",(time.time(),title[:300],"queued",0,total,""))
        return cur.lastrowid
def update_job(jid,**kw):
    if not kw: return
    cols=", ".join(f"{k}=?" for k in kw)
    with _lock,_db() as c: c.execute(f"UPDATE jobs SET {cols} WHERE id=?",(*kw.values(),jid))
def get_job(jid):
    with _db() as c:
        r=c.execute("SELECT * FROM jobs WHERE id=?",(jid,)).fetchone(); return dict(r) if r else None
def list_jobs(limit=30):
    with _db() as c: return [dict(r) for r in c.execute("SELECT * FROM jobs ORDER BY id DESC LIMIT ?",(limit,))]
def recover_jobs():
    """Restart par running jobs queued ho jate hain (recovery), completed nahi bante jhoot se."""
    with _lock,_db() as c:
        cur=c.execute("UPDATE jobs SET status='queued' WHERE status='running'"); return cur.rowcount

def add_memory(text):
    text=str(text).strip()[:500]
    if not text: raise ValueError("Memory khaali hai")
    with _lock,_db() as c:
        cur=c.execute("INSERT INTO memory(ts,text) VALUES(?,?)",(time.time(),text)); return cur.lastrowid
def list_memory(limit=50):
    with _db() as c: return [dict(r) for r in c.execute("SELECT * FROM memory ORDER BY id DESC LIMIT ?",(limit,))]
def delete_memory(mid):
    with _lock,_db() as c:
        cur=c.execute("DELETE FROM memory WHERE id=?",(mid,)); return cur.rowcount>0
def clear_memory():
    with _lock,_db() as c:
        cur=c.execute("DELETE FROM memory"); return cur.rowcount

# --- JARVIS upgrade: persistent conversation + searchable memory ---
def _ensure_v2():
    with _lock, _db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS conversation(id INTEGER PRIMARY KEY, ts REAL, role TEXT, content TEXT);
        CREATE TABLE IF NOT EXISTS memory_meta(id INTEGER PRIMARY KEY, category TEXT DEFAULT 'general', pinned INTEGER DEFAULT 0);
        """)
_ensure_v2()

def add_conversation(role, content):
    content = str(content).strip()[:4000]
    if not content or role not in ("user", "assistant"):
        return None
    with _lock, _db() as c:
        cur = c.execute("INSERT INTO conversation(ts,role,content) VALUES(?,?,?)",
                        (time.time(), role, content))
        c.execute("DELETE FROM conversation WHERE id NOT IN "
                  "(SELECT id FROM conversation ORDER BY id DESC LIMIT 500)")
        return cur.lastrowid

def list_conversation(limit=50):
    with _db() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT * FROM conversation ORDER BY id DESC LIMIT ?", (limit,))]
    return list(reversed(rows))

def clear_conversation():
    with _lock, _db() as c:
        return c.execute("DELETE FROM conversation").rowcount

def _tokens(text):
    import re as _re
    stop = {"the","a","an","is","hai","mera","meri","mujhe","kya","kar","karo",
            "and","or","to","of","in","mein","ye","woh","senzo","please"}
    return {w for w in _re.findall(r"[\w\u0600-\u06FF\u0900-\u097F]+", str(text).lower())
            if len(w) > 2 and w not in stop}

def search_memory(query="", limit=20):
    """Relevance ranking: token overlap + pinned + recency. Empty query = recent."""
    rows = list_memory(200)
    q = _tokens(query)
    scored = []
    for i, r in enumerate(rows):
        overlap = len(q & _tokens(r["text"])) if q else 0
        if q and overlap == 0:
            continue
        scored.append((overlap * 10 - i * 0.01, r))
    scored.sort(key=lambda s: -s[0])
    return [r for _, r in scored[:limit]]

def relevant_memory(query, limit=5):
    return search_memory(query, limit)

def update_memory(mid, text):
    text = str(text).strip()[:500]
    if not text:
        raise ValueError("Memory khaali hai")
    with _lock, _db() as c:
        cur = c.execute("UPDATE memory SET text=?, ts=? WHERE id=?",
                        (text, time.time(), mid))
        return cur.rowcount > 0

# --- session permission scopes (remembered Yes, destructive still confirms) ---
def grant_scope(scope):
    _permission_scopes.add(scope); audit("permission_scope_granted", scope)
    return sorted(_permission_scopes)
def revoke_scopes():
    _permission_scopes.clear(); audit("permission_scopes_revoked", "")
    return []
def has_scope(scope):
    return scope in _permission_scopes
def permission_scopes():
    return sorted(_permission_scopes)


def claim_approval(aid, max_age_s=600):
    """Atomic pending->executing claim; stale approvals expire."""
    with _lock, _db() as c:
        row = c.execute("SELECT ts,status FROM approvals WHERE id=?", (aid,)).fetchone()
        if not row:
            return "missing"
        if row["status"] != "pending":
            return row["status"]
        if time.time() - row["ts"] > max_age_s:
            c.execute("UPDATE approvals SET status='expired' WHERE id=? AND status='pending'", (aid,))
            return "expired"
        cur = c.execute("UPDATE approvals SET status='executing' WHERE id=? AND status='pending'", (aid,))
        return "claimed" if cur.rowcount else "taken"
