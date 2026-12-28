"""GitHub integration: public read + optional user token (secret store, never returned).
Write actions are NOT exposed here; they stay approval-gated elsewhere."""
import json, re, urllib.request, urllib.error
from . import store
API="https://api.github.com"
def _get(path):
    headers={"Accept":"application/vnd.github+json","User-Agent":"SENZO"}
    tok=store.get_secret("github")
    if tok: headers["Authorization"]="Bearer "+tok
    req=urllib.request.Request(API+path,headers=headers)
    try:
        with urllib.request.urlopen(req,timeout=12) as r:
            return r.status,json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code,{"error":e.reason}
    except Exception as e:
        return 0,{"error":str(e)}
def repo(full):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+",full or ""): raise ValueError("Repo owner/name likho, maslan mrmohsinraza/SENZO")
    code,d=_get("/repos/"+full)
    if code!=200: return {"ok":False,"http":code,"detail":d.get("error","GitHub jawab nahi"),"repo":full}
    store.audit("github_repo",full)
    return {"ok":True,"full_name":d["full_name"],"description":d.get("description"),"private":d["private"],
      "stars":d["stargazers_count"],"forks":d["forks_count"],"open_issues":d["open_issues_count"],
      "language":d.get("language"),"topics":d.get("topics",[]),"url":d["html_url"],
      "updated_at":d.get("updated_at"),"default_branch":d.get("default_branch")}
def search(q):
    q=(q or "").strip()[:120]
    if not q: raise ValueError("Search khaali hai")
    from urllib.parse import quote
    code,d=_get("/search/repositories?q="+quote(q)+"&per_page=5")
    if code!=200: return {"ok":False,"http":code,"detail":d.get("error","GitHub jawab nahi")}
    return {"ok":True,"total":d.get("total_count",0),"items":[
      {"full_name":i["full_name"],"stars":i["stargazers_count"],"description":i.get("description"),"url":i["html_url"]}
      for i in d.get("items",[])]}
def status():
    return {"configured":bool(store.get_secret("github")),"note":"Token optional hai; public repos bina token parhe jate hain. Token kabhi wapas nahi dikhaya jata."}
