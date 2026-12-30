"""Background autonomous jobs: UNDERSTAND>PLAN>PERMISSIONS>EXECUTE>OBSERVE>VERIFY>REPORT.
Persistent in SQLite, thread executor, cancel, recovery. Report file workspace_files/reports/."""
import os, threading, time
from . import agents, providers, store
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _run(jid,title):
    try:
        if store.emergency_stopped(): store.update_job(jid,status="blocked",result="Emergency stop ON"); return
        store.update_job(jid,status="running",step=1); agents.set_state("architect","working",title)
        plan=f"Plan: 1) Samjho: {title} 2) Research/analysis 3) Report likho 4) QA verify"
        store.update_job(jid,step=2); agents.set_state("developer","working",title)
        # EXECUTE: provider chat (mock labelled if no key) — kabhi fake success nahi
        r=providers.chat("Research task, concise report banao: "+title)
        if store.get_job(jid)["cancel"]: store.update_job(jid,status="cancelled",result="User ne cancel kiya"); return
        store.update_job(jid,step=3)
        d=os.path.join(BASE,"workspace_files","reports"); os.makedirs(d,exist_ok=True)
        path=os.path.join(d,f"job-{jid}.md")
        with open(path,"w",encoding="utf-8") as f:
            f.write(f"# SENZO Job {jid}\n\nTask: {title}\n\n{plan}\n\nProvider: {r.get('provider')} mock={r.get('mock')}\n\n{r.get('reply','')}\n")
        # VERIFY independent QA: file exists + non-empty
        agents.set_state("qa","working",title)
        ok=os.path.exists(path) and os.path.getsize(path)>50
        store.update_job(jid,step=4,status=("mock" if r.get("mock") else "done") if ok and not store.get_job(jid)["cancel"] else "cancelled" if store.get_job(jid)["cancel"] else "failed",
            result=(f"Report: workspace_files/reports/job-{jid}.md ({os.path.getsize(path)} bytes), mock={r.get('mock')}" if ok else "QA verify fail"))
        agents.set_state("qa","done" if ok else "error",title); store.audit("job_done",f"#{jid} ok={ok}")
    except Exception as e:
        store.update_job(jid,status="failed",result=str(e)[:500]); store.audit("job_failed",f"#{jid}: {e}")
def start(title):
    if store.emergency_stopped(): raise PermissionError("Emergency stop ON hai")
    jid=store.create_job(title); threading.Thread(target=_run,args=(jid,title),daemon=True).start()
    store.audit("job_started",f"#{jid} {title}"); return store.get_job(jid)
def cancel(jid):
    j=store.get_job(jid)
    if not j: raise KeyError("Job nahi mila")
    store.update_job(jid,cancel=1,status="cancelled" if j["status"] in("queued","running") else j["status"])
    return store.get_job(jid)
def recover():
    n=store.recover_jobs()
    for j in store.list_jobs(50):
        if j["status"]=="queued":
            threading.Thread(target=_run,args=(j["id"],j["title"]),daemon=True).start()
    return n
