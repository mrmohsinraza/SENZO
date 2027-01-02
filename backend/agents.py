"""Agent monitor entries. Independent agent loops are not implemented yet."""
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
