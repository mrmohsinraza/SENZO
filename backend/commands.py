"""Natural Hinglish/English desktop commands -> approval-gated step plans.

Examples understood:
- "Excel kholo phir usme Mohsin Raza likho"
- "Excel kholo aur us mein ye likho: Hello SENZO"
- "Notepad open karo, phir Salam likh do"
- "Open Excel and type Mohsin"
- "Excel mein Mohsin likho" (launch + type)

This module only parses. Execution still goes through tools.request_tool /
tools.decide, so nothing runs without the user's approval.
"""
import re

APP_ALIASES = [
    ("excel", r"(?:ms\s*)?excel|ایکسل|एक्सेल"),
    ("word", r"(?:ms\s*|microsoft\s*)?word|ورڈ|वर्ड"),
    ("powerpoint", r"power\s*point|پاور\s*پوائنٹ"),
    ("chrome", r"chrome|کروم"),
    ("vscode", r"vs\s*code|visual\s+studio\s+code"),
    ("notepad", r"notepad|نوٹ\s*پیڈ"),
    ("calculator", r"calculator|calc|کیلکولیٹر"),
    ("explorer", r"file\s+explorer|explorer|my\s+computer"),
    ("browser", r"browser|براؤزر"),
]
OPEN_RE = re.compile(
    r"\b(open|launch|start|kholo|khol\s*do|kholna|chalao|chala\s*do)\b|کھولو|खोलो",
    re.I)
WRITE_RE = re.compile(
    r"\b(likho|likh\s*do|likhna|type\s*karo|type|write)\b|لکھو|लिखो", re.I)
# Filler words that are not part of the text to type.
FILLER = {
    "phir", "aur", "usme", "us", "mein", "me", "is", "isme", "ye", "yeh",
    "yehi", "kuch", "please", "zara", "bhai", "senzo", "then", "and",
    "in", "it", "this", "that", "do", "karo", "kar", "bhi", "to", "par",
    "pe", "اس", "میں", "پھر", "اور", "یہ",
}
WAIT_SECONDS = {"excel": 3.0, "word": 3.0, "powerpoint": 3.0, "vscode": 3.0,
                "chrome": 2.0, "browser": 2.0}


def _find_app(message):
    for name, alias in APP_ALIASES:
        if re.search(r"(?<!\w)(?:" + alias + r")(?!\w)", message, re.I):
            return name
    return None


def _clean_text(text):
    text = text.strip(" \t\r\n\"'“”‘’`")
    # Drop leading filler/connectors, keep the user's actual words.
    changed = True
    while changed and text:
        changed = False
        parts = text.split(None, 1)
        if parts[0].strip(",:;").lower() in FILLER:
            text = parts[1].strip() if len(parts) > 1 else ""
            changed = True
    return text.strip(" \t\r\n\"'“”‘’`.,")


def _extract_text(message, write_match):
    # 1) Quoted text wins: likho "Mohsin Raza"
    q = re.search(r"[\"“]([^\"”]{1,500})[\"”]", message)
    if q:
        return q.group(1).strip()
    # 2) Text after a colon: ye likho: Mohsin Raza
    if ":" in message:
        after = message.split(":", 1)[1].strip()
        if after:
            return _clean_text(after)
    before = message[:write_match.start()]
    after = message[write_match.end():]
    # 3) "usme Mohsin likho" -> text sits before the write verb, after
    #    the app/open part. Take the last clause before the verb.
    clause = re.split(r"\b(?:phir|then|aur|and)\b|پھر|اور|,|;", before, flags=re.I)[-1]
    clause = re.sub(r"(?<!\w)(?:usme|us\s+mein|isme|is\s+mein|mein|me|in\s+it|"
                    + "|".join(a for _, a in APP_ALIASES) + r")(?!\w)",
                    " ", clause, flags=re.I)
    text = _clean_text(clause)
    if text:
        return text
    # 4) "likho Mohsin" / "type Mohsin" -> text after the verb.
    return _clean_text(after)


def parse_natural_command(message):
    """Return a step plan dict, or None if this is normal chat."""
    msg = (message or "").strip()
    if not msg:
        return None
    app = _find_app(msg)
    write = WRITE_RE.search(msg)
    opened = bool(OPEN_RE.search(msg))
    if not app and not write:
        return None
    if app and not opened and not write:
        return None  # e.g. "Excel kya hai?" stays normal chat
    if write and not app and not opened:
        # Bare "Mohsin likho" — type into whatever is focused.
        text = _extract_text(msg, write)
        if not text:
            return {"needs_text": True, "app": None, "steps": [],
                    "summary": "Kya likhun? Text batao, maslan: likho Mohsin"}
        return {"app": None, "text": text,
                "steps": [{"action": "type_text", "text": text}],
                "summary": f"1) Type karo: {text}"}
    if not app:
        return None
    steps = [{"action": "app_launch", "app": app}]
    text = _extract_text(msg, write) if write else ""
    if write and not text:
        return {"needs_text": True, "app": app, "steps": steps,
                "summary": f"{app} khol kar kya likhun? Text batao, "
                           f"maslan: {app} kholo phir Mohsin likho"}
    if text:
        steps.append({"action": "wait", "seconds": WAIT_SECONDS.get(app, 1.5)})
        steps.append({"action": "type_text", "text": text})
        summary = f"1) {app} kholo  2) Thora wait  3) Type karo: {text}"
    else:
        summary = f"1) {app} kholo"
    return {"app": app, "text": text or None, "steps": steps, "summary": summary}
