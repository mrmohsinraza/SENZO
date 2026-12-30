"""Full natural Hinglish/English commands -> one approval-gated step plan.

Mohsin bolta hai jese dost se baat karta hai, ek lambi saans mein:
  "senzo bhai zara excel khol do phir usme mera naam Mohsin Raza likh do
   phir enter dabao aur save kar do"
  "notepad kholo aur salam likho phir neeche scroll karo"
  "chrome kholo youtube likho enter dabao"
  "window band kar do" / "copy karo phir paste karo" / "save kar do"
Spelling ki ghaltiyan bhi chalti hain: eksel, krom, not pad, kalkulator.
Urdu script bhi: ایکسل کھولو پھر محسن لکھو

Ye module sirf parse karta hai. Execute hamesha tools.request_tool/decide
se hota hai, yani approval ke baghair kuch nahi chalta. Normal sawal
("Excel kya hai?", "mujhe Excel samjhao") command nahi banta.
"""
import re

# app name -> bolne/likhne ke saare aam tareeqay (ghalat spelling samait)
APP_ALIASES = [
    ("excel", r"(?:ms\s*)?(?:excel|eksel|exel|axcel)|ایکسل|एक्सेल"),
    ("word", r"(?:ms\s*|microsoft\s*)?(?:word|ward)|ورڈ|वर्ड"),
    ("powerpoint", r"power\s*point|پاور\s*پوائنٹ"),
    ("chrome", r"chrome|krom|کروم"),
    ("vscode", r"vs\s*code|visual\s+studio\s+code"),
    ("notepad", r"notepad|note\s*pad|نوٹ\s*پیڈ"),
    ("calculator", r"calculator|kalkulator|calc|کیلکولیٹر"),
    ("explorer", r"file\s+explorer|explorer|my\s+computer|files?\s+kholo"),
    ("browser", r"browser|brauzer|براؤزر"),
]
APP_RE = {name: re.compile(r"(?<!\w)(?:" + alias + r")(?!\w)", re.I)
          for name, alias in APP_ALIASES}
OPEN_RE = re.compile(
    r"\b(open|launch|start|kholo|khol|kholna|khol\s*do|khol\s*karo|chalao|"
    r"chala\s*do|chala\s*karo|on\s*karo)\b|کھولو|खोलो", re.I)
WRITE_RE = re.compile(
    r"\b(likho|likh\s*do|likhna|likh\s*karo|type\s*karo|type|write)\b|لکھو|लिखो", re.I)
# Sawaal wale alfaaz: in ke saath action verb na ho to normal chat hai.
QUESTION_RE = re.compile(
    r"\b(kya|kyun|kyu|kaise|kesay|samjhao|seekhna|seekho|batao|matlab|"
    r"what|why|how|explain|teach)\b", re.I)
FILLER = {
    "phir", "aur", "usme", "us", "mein", "me", "is", "isme", "ye", "yeh",
    "yehi", "kuch", "please", "zara", "bhai", "senzo", "then", "and",
    "in", "it", "this", "that", "do", "karo", "kar", "bhi", "to", "par",
    "pe", "mera", "meri", "naam", "name", "likh", "اب", "اس", "میں", "پھر",
    "اور", "یہ", "میرا", "نام",
}
WAIT_SECONDS = {"excel": 3.0, "word": 3.0, "powerpoint": 3.0, "vscode": 3.0,
                "chrome": 2.0, "browser": 2.0}
CONTROL_ACTIONS = {"type_text", "key_press", "hotkey", "mouse_scroll",
                   "window_action", "app_switch", "mouse_click"}

# Ek clause mein pehchanay janay walay kaam, tartib ke saath.
KEY_ACTIONS = [
    (re.compile(r"\b(enter|انٹر)\b.{0,12}\b(dabao|press|karo|do)?\b", re.I), "enter", "Enter dabao"),
    (re.compile(r"\b(tab)\b.{0,12}\b(dabao|press|karo)?\b", re.I), "tab", "Tab dabao"),
    (re.compile(r"\b(esc|escape)\b.{0,12}\b(dabao|press|karo)?\b", re.I), "esc", "Esc dabao"),
    (re.compile(r"\b(backspace)\b", re.I), "backspace", "Backspace dabao"),
    (re.compile(r"\b(space)\b.{0,12}\b(dabao|press|karo)?\b", re.I), "space", "Space dabao"),
]
HOTKEY_ACTIONS = [
    (re.compile(r"\b(save|محفوظ)\b\s*(kar\s*do|karo|do)?\b", re.I), ["ctrl", "s"], "Save karo (Ctrl+S)"),
    (re.compile(r"\b(copy|کاپی)\b\s*(kar\s*do|karo|do)?\b", re.I), ["ctrl", "c"], "Copy karo (Ctrl+C)"),
    (re.compile(r"\b(paste|پیسٹ)\b\s*(kar\s*do|karo|do)?\b", re.I), ["ctrl", "v"], "Paste karo (Ctrl+V)"),
    (re.compile(r"\b(cut)\b\s*(kar\s*do|karo|do)?\b", re.I), ["ctrl", "x"], "Cut karo (Ctrl+X)"),
    (re.compile(r"\b(undo|wapas\s*karo)\b", re.I), ["ctrl", "z"], "Undo karo (Ctrl+Z)"),
    (re.compile(r"\b(sab\s*select|select\s*all)\b", re.I), ["ctrl", "a"], "Sab select karo (Ctrl+A)"),
    (re.compile(r"\b(new\s*tab|naya\s*tab|nayi\s*tab)\b", re.I), ["ctrl", "t"], "Naya tab kholo (Ctrl+T)"),
]
SCROLL_RE = re.compile(
    r"\b(scroll|neeche|neechay|upar|uper|down|up)\b", re.I)
WINDOW_RE = [
    (re.compile(r"\b(window|ye|isay|isko)?\s*(band|close)\s*(kar\s*do|karo|do)?\b", re.I),
     "close", "Window band karo"),
    (re.compile(r"\b(minimize|chhoti|choti)\b", re.I), "minimize", "Window chhoti karo"),
    (re.compile(r"\b(maximize|bari|badi|full\s*screen)\b", re.I), "maximize", "Window bari karo"),
]
SWITCH_RE = re.compile(r"\b(doosri|dusri|next)\s*(app|window)\b|\bapp\s*switch\b", re.I)


def _find_apps(message):
    """Saari apps jo boli gayin, bolne ki tartib mein."""
    hits = []
    for name, rx in APP_RE.items():
        for m in rx.finditer(message):
            hits.append((m.start(), name))
    hits.sort()
    out = []
    for _, name in hits:
        if name not in out:
            out.append(name)
    return out


def _clean_text(text):
    text = text.strip(" \t\r\n\"'“”‘’`")
    changed = True
    while changed and text:
        changed = False
        parts = text.split(None, 1)
        if parts[0].strip(",:;").lower() in FILLER:
            text = parts[1].strip() if len(parts) > 1 else ""
            changed = True
    # Aakhir ke filler/action alfaaz bhi hatao: "Mohsin likho phir enter"
    text = re.split(r"\b(?:phir|then|aur|and)\b|پھر|اور", text, flags=re.I)[0]
    return text.strip(" \t\r\n\"'“”‘’`.,")


def _extract_text(message, write_match):
    q = re.search(r"[\"“]([^\"”]{1,500})[\"”]", message)
    if q:
        return q.group(1).strip()
    if ":" in message:
        after = message.split(":", 1)[1].strip()
        if after:
            return _clean_text(after)
    before = message[:write_match.start()]
    after = message[write_match.end():]
    clause = re.split(r"\b(?:phir|then|aur|and)\b|پھر|اور|,|;", before, flags=re.I)[-1]
    clause = re.sub(r"(?<!\w)(?:usme|us\s+mein|isme|is\s+mein|mein|me|in\s+it|"
                    + "|".join(a for _, a in APP_ALIASES) + r")(?!\w)",
                    " ", clause, flags=re.I)
    clause = OPEN_RE.sub(" ", clause)
    text = _clean_text(clause)
    if text:
        return text
    return _clean_text(after)


def _clauses(message):
    """Lambi boli hui command ko kaam walay hisson mein toro, tartib wahi."""
    parts = re.split(r"\b(?:phir|then)\b|پھر|;|\n", message, flags=re.I)
    return [p.strip(" ,") for p in parts if p.strip(" ,")]



# --- JARVIS upgrade intents: YouTube/site, notes, Excel report, remember ---
SITE_ALIASES = [
    ("youtube", "https://www.youtube.com", r"youtube|you\s*tube|یوٹیوب"),
    ("google", "https://www.google.com", r"google|گوگل"),
    ("github", "https://github.com/mrmohsinraza", r"github|گٹ\s*ہب"),
    ("linkedin", "https://www.linkedin.com/in/mr-mohsinraza/", r"linkedin|لنکڈ\s*ان"),
]
REMEMBER_RE = re.compile(
    r"^(?:senzo[, ]*)?(?:remember(?:\s+that)?|yaad\s+rakho(?:\s+ke)?|"
    r"note\s+kar\s*lo(?:\s+ke)?)\s*[:,-]?\s*(.+)$", re.I)
NOTES_RE = re.compile(
    r"\b(?:create|make|banao|bana\s*do|likho|write)\b[^.]*\bnotes?\b|"
    r"\bnotes?\b[^.]*\b(?:create|make|banao|bana\s*do)\b", re.I)
REPORT_RE = re.compile(
    r"\b(?:prepare|make|create|banao|bana\s*do|tayyar)\b[^.]*\breport\b|"
    r"\breport\b[^.]*\b(?:prepare|banao|tayyar)\b", re.I)

def _special_intent(msg):
    m = REMEMBER_RE.match(msg)
    if m and len(m.group(1).strip()) > 2:
        text = m.group(1).strip()
        return {"app": None, "text": text, "intent": "remember",
                "steps": [{"action": "remember", "text": text}],
                "summary": "1) Yaad rakho: " + text, "needs_control": False}
    low = msg.lower()
    opened = bool(OPEN_RE.search(msg))
    for name, url, alias in SITE_ALIASES:
        # "chrome kholo youtube likho" = type karna hai, site kholna nahi
        wm = WRITE_RE.search(msg)
        sm = re.search(r"(?<!\w)(?:" + alias + r")(?![\w])", msg, re.I)
        if wm and sm and sm.start() < wm.start():
            continue
        if opened and re.search(r"(?<!\w)(?:" + alias + r")(?![\w])", msg, re.I):
            # explicit URL in message wins if allowlisted host
            um = re.search(r"https?://[^\s]+", msg)
            steps = [{"action": "open_url", "url": um.group(0) if um else url}]
            return {"app": "browser", "text": None, "intent": "open_site",
                    "steps": steps,
                    "summary": f"1) Browser mein {name} kholo",
                    "needs_control": False}
    if NOTES_RE.search(msg):
        q = re.search(r"[\"\u201c]([^\"\u201d]{1,500})[\"\u201d]", msg)
        content = q.group(1).strip() if q else ""
        if not content and ":" in msg:
            content = msg.split(":", 1)[1].strip()
        if not content:
            m2 = re.search(r"notes?\s+(?:banao|bana\s*do|likho)?\s*(.+)$", msg, re.I)
            if m2 and len(m2.group(1).strip()) > 3:
                content = m2.group(1).strip()
        steps = [{"action": "note_create", "content": content}]
        return {"app": None, "text": content or None, "intent": "notes",
                "steps": steps, "summary": "1) Notes file banao aur save karo",
                "needs_control": False}
    if REPORT_RE.search(msg):
        steps = [{"action": "report_create", "title": "SENZO Report"}]
        labels = ["1) Excel report file (CSV) banao"]
        if re.search(r"excel|eksel|ایکسل", low):
            steps.append({"action": "open_report"})
            labels.append("2) Report Excel mein kholo")
        return {"app": "excel", "text": None, "intent": "report",
                "steps": steps, "summary": "  ".join(labels),
                "needs_control": False}
    return None

def parse_natural_command(message):
    """Poora plan ek saath. None = normal chat hai, command nahi."""
    msg = (message or "").strip()
    if not msg:
        return None
    special = _special_intent(msg)
    if special:
        return special
    low = msg.lower()
    apps = _find_apps(msg)
    write = WRITE_RE.search(msg)
    opened = bool(OPEN_RE.search(msg))
    has_key = any(rx.search(msg) for rx, _, _ in KEY_ACTIONS)
    has_hotkey = any(rx.search(msg) for rx, _, _ in HOTKEY_ACTIONS)
    has_scroll = bool(SCROLL_RE.search(msg)) and bool(
        re.search(r"\b(scroll|neeche|neechay|upar|uper)\b", low))
    has_window = any(rx.search(msg) for rx, _, _ in WINDOW_RE)
    has_switch = bool(SWITCH_RE.search(msg))
    any_action = bool(write or has_key or has_hotkey or has_scroll
                      or has_window or has_switch or (apps and opened))
    if not any_action:
        return None
    # "Excel kya hai / samjhao" jesa sawal, koi action verb nahi -> chat
    imperative = bool(re.search(
        r"\b(kholo|khol\s*do|likho|likh\s*do|dabao|kar\s*do|chalao)\b|کھولو|لکھو",
        msg, re.I))
    if QUESTION_RE.search(msg) and not imperative:
        return None
    if apps and not opened and not write and not (has_key or has_hotkey
                                                  or has_scroll or has_window):
        return None

    steps, labels = [], []

    def add(step, label):
        if steps and steps[-1] == step:
            return
        steps.append(step); labels.append(label)

    # Har clause apni tartib se: pehle app khulay, phir likhay, phir baqi.
    text = _extract_text(msg, write) if write else ""
    if write and not text:
        return {"needs_text": True, "app": apps[0] if apps else None,
                "steps": [], "summary": "Kya likhun? Text batao, maslan: "
                "Excel kholo phir Mohsin Raza likho"}
    launched = set()
    for clause in _clauses(msg):
        cl_apps = _find_apps(clause)
        cl_open = bool(OPEN_RE.search(clause))
        cl_write = WRITE_RE.search(clause)
        cl_close = bool(re.search(r"\b(band|close)\b", clause, re.I))
        for app in cl_apps:
            if cl_close and not cl_open:
                continue
            if (cl_open or cl_write) and app not in launched:
                add({"action": "app_launch", "app": app}, f"{app} kholo")
                launched.add(app)
                if text or has_key or has_hotkey:
                    add({"action": "wait",
                         "seconds": WAIT_SECONDS.get(app, 1.5)}, "Thora wait")
        if cl_write and text:
            add({"action": "type_text", "text": text}, f"Type karo: {text}")
        for rx, key, label in KEY_ACTIONS:
            if rx.search(clause) and re.search(
                    r"\b(dabao|press|karo|do|enter|tab|esc|space|backspace)\b",
                    clause, re.I):
                # "enter" akela bhi kaam hai jab clause mein aur kuch na ho
                if key == "enter" or re.search(r"\b(dabao|press)\b", clause, re.I) \
                        or len(clause.split()) <= 3:
                    add({"action": "key_press", "key": key}, label)
        for rx, keys, label in HOTKEY_ACTIONS:
            if rx.search(clause):
                add({"action": "hotkey", "keys": keys}, label)
        if re.search(r"\b(scroll|neeche|neechay|upar|uper)\b", clause, re.I):
            down = bool(re.search(r"\b(neeche|neechay|down)\b", clause, re.I))
            add({"action": "mouse_scroll", "amount": -600 if down else 600},
                "Neeche scroll karo" if down else "Upar scroll karo")
        for rx, win, label in WINDOW_RE:
            if rx.search(clause) and not (win == "close" and cl_apps and cl_open):
                step = {"action": "window_action", "window": win}
                if win == "close":
                    step["confirm_destructive"] = True
                add(step, label)
        if SWITCH_RE.search(clause):
            add({"action": "app_switch"}, "Doosri app par jao")
    # Clause torney se kuch reh gaya ho to aakhir mein jor do (tartib qareeb rehti hai)
    if text and not any(s["action"] == "type_text" for s in steps):
        if apps and apps[0] not in launched:
            add({"action": "app_launch", "app": apps[0]}, f"{apps[0]} kholo")
            add({"action": "wait", "seconds": WAIT_SECONDS.get(apps[0], 1.5)},
                "Thora wait")
        add({"action": "type_text", "text": text}, f"Type karo: {text}")
    if not steps:
        return None
    # Wait sirf tab jab us ke baad asal kaam ho
    while steps and steps[-1]["action"] == "wait":
        steps.pop(); labels.pop()
    steps, labels = steps[:8], labels[:8]
    summary = "  ".join(f"{i+1}) {label}" for i, label in enumerate(labels))
    return {"app": apps[0] if apps else None, "text": text or None,
            "steps": steps, "summary": summary,
            "needs_control": any(s["action"] in CONTROL_ACTIONS for s in steps)}
