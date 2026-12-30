"""Central tool registry: id, level (1 low,2 controlled,3 high), permission, timeout, verify."""
from . import store
TOOLS=[
 {"id":"file_read","level":1,"desc":"Permitted file parho (sandbox)","permission":"sandbox","timeout":10,"verify":"content length"},
 {"id":"app_launch","level":1,"desc":"Allowlisted app kholo","permission":"allowlist","timeout":20,"verify":"launch result"},
 {"id":"terminal","level":2,"desc":"Allowlisted terminal command","permission":"approval/session-agree","timeout":15,"verify":"exit/output"},
 {"id":"file_write","level":2,"desc":"Sandbox file likho (overwrite=level3)","permission":"approval/session-agree","timeout":10,"verify":"file exists"},
 {"id":"natural_workflow","level":2,"desc":"Multi-step natural command","permission":"control+approval/session-agree","timeout":60,"verify":"step results"},
 {"id":"control_mouse_click","level":2,"desc":"Mouse click","permission":"control","timeout":10,"verify":"dry-run/real label"},
 {"id":"control_type_text","level":2,"desc":"Text type karo","permission":"control","timeout":15,"verify":"step result"},
 {"id":"github_read","level":1,"desc":"GitHub public repo/search parho","permission":"read-only","timeout":12,"verify":"http status"},
 {"id":"memory","level":1,"desc":"Saved memory add/list/delete","permission":"local","timeout":5,"verify":"row count"},
 {"id":"control_mouse_move","level":2,"desc":"Mouse move","permission":"control","timeout":10,"verify":"dry-run/real label"},
 {"id":"control_mouse_scroll","level":2,"desc":"Scroll","permission":"control","timeout":10,"verify":"dry-run/real label"},
 {"id":"control_type_text","level":2,"desc":"Text type","permission":"control","timeout":15,"verify":"step result"},
 {"id":"control_key_press","level":2,"desc":"Key press","permission":"control","timeout":10,"verify":"step result"},
 {"id":"control_hotkey","level":2,"desc":"Hotkey","permission":"control","timeout":10,"verify":"step result"},
 {"id":"control_app_switch","level":2,"desc":"App switch","permission":"control","timeout":10,"verify":"step result"},
 {"id":"control_window_action","level":3,"desc":"Window band/min/max (close=high risk)","permission":"control+confirm","timeout":10,"verify":"step result"},
]
def level(tool,params=None):
    from . import tools
    if tools.is_destructive_tool(tool,params or {}): return 3
    for t in TOOLS:
        if t["id"]==tool: return t["level"]
    if tool.startswith("control_"): return 2
    return 2
def listing():
    out=[]
    for t in TOOLS:
        en=store.get_setting("tool_enabled_"+t["id"],"1")=="1"
        out.append({**t,"enabled":en})
    return out
def set_enabled(tool,on):
    if tool not in [t["id"] for t in TOOLS]: raise ValueError("Unknown tool")
    store.set_setting("tool_enabled_"+tool,"1" if on else "0"); store.audit("tool_enabled",f"{tool}={on}")
    return listing()
def enabled(tool):
    return store.get_setting("tool_enabled_"+tool,"1")=="1"
