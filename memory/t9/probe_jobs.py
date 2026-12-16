"""Probe 5.4 background jobs (read only for the books): Check everything + one Excel, poll until done."""
import sys, time, json
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session
API = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0]
V = f"{API}/api/owner-app/v1"
s = login_session(sys.argv[1], sys.argv[2])
def wait(job):
    t = time.time()
    while job["status"] in ("queued", "running") and time.time() - t < 280:
        time.sleep(3)
        job = s.get(f"{V}/jobs/{job['id']}").json()["job"]
        print("   ", job["status"], job.get("done"), "/", job.get("total"), flush=True)
    return job
j = s.post(f"{V}/jobs/files/{sys.argv[3]}/excel").json()
print("file start", j.get("job", j).get("status"))
j = wait(j["job"]); print("file", j["status"], j.get("file"), j.get("error"))
r = s.get(f"{V}/jobs/{j['id']}/file"); print("bytes", r.status_code, len(r.content), r.headers.get("content-disposition"))
j = s.post(f"{V}/jobs/check").json()["job"]; print("check start", j["status"], j["total"])
j = wait(j)
res = j.get("result") or {}
print("check", j["status"], "ok", res.get("ok"), "reports", len(res.get("reports", [])), "failed", [r["report"]["id"] for r in res.get("reports", []) if not r["ok"] and not r.get("nothing_to_compare") and not r.get("nothing_to_pick")][:20], j.get("error"))
