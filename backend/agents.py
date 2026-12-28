"""4-agent monitor: Architect, UI/UX, Lead Developer, QA. No agent approves own work."""
AGENTS = [
    {"id": "architect", "name": "Architect & Planner", "role": "Plan, risk, acceptance criteria"},
    {"id": "designer", "name": "UI/UX Designer", "role": "Interface, layout, animation"},
    {"id": "developer", "name": "Lead Developer", "role": "Code, tools, integration"},
    {"id": "qa", "name": "QA Engineer & Reviewer", "role": "Independent test, reject ka haq"},
]
_state = {a["id"]: {"status": "idle", "current": ""} for a in AGENTS}

def set_state(agent_id, status, current=""):
    if agent_id in _state:
        _state[agent_id] = {"status": status, "current": current[:200]}

def monitor():
    return [{**a, **_state[a["id"]]} for a in AGENTS]

def run_pipeline(title):
    """Record the dev cycle states for a task (plan -> design -> build -> QA)."""
    steps = []
    for aid, label in [("architect", "Plan banaya"), ("designer", "Interface check"),
                       ("developer", "Execute kiya"), ("qa", "Independent verify")]:
        set_state(aid, "done", title); steps.append(f"{aid}: {label}")
    return steps
