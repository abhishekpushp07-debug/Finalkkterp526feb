"""Build disposable test environment N in /tmp/audit/envN: own mongod (27018+N), own server (8031+N), copy of code; never the preview DB.
Usage: python3 make_env.py N   (re-run after a pod restart; everything under /tmp is throwaway)."""
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

N = int(sys.argv[1])
PORT, MPORT = 8031 + N, 27018 + N
E = Path(f"/tmp/audit/env{N}")
ARCHIVE = Path("/tmp/audit/db.archive")
PREVIEW = dict(l.split("=", 1) for l in Path("/app/backend/.env").read_text().splitlines() if "=" in l)
URL = re.compile(r"https://[a-z0-9\-]+\.preview\.emergentagent\.com")
EXTERNAL = ["SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "UPSTASH_REDIS_REST_URL", "UPSTASH_REDIS_REST_TOKEN", "STRIPE_API_KEY",
            "EMERGENT_LLM_KEY", "WEBHOOK_CRON_API_URL", "INTEGRATION_PROXY_URL", "integration_proxy_url"]


def sh(cmd, timeout=300):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise SystemExit(f"FAILED: {cmd[:120]}\n{r.stdout[-500:]}{r.stderr[-800:]}")
    return r.stdout


def archive():
    """One read-only dump of the preview DB (mongodump only reads)."""
    if ARCHIVE.exists():
        return
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    uri, db = PREVIEW["MONGO_URL"].strip('"'), PREVIEW["DB_NAME"].strip('"')
    sh(f'mongodump --uri="{uri}" --db="{db}" --archive={ARCHIVE} --gzip --quiet')


def rewrite(text, code_only=False):
    t = text.replace("/app/frontend/.env", f"{E}/frontend.env").replace("/app/backend/.env", f"{E}/backend/.env")
    t = URL.sub(f"http://127.0.0.1:{PORT}", t)
    for host in ("127.0.0.1:8001", "localhost:8001", "0.0.0.0:8001"):
        t = t.replace(host, f"127.0.0.1:{PORT}")
    for q in ('"', "'"):
        for sub in ("backend", "tests", "test_reports", "artifacts", ".cleanup-snapshots", ".emergent", "backups", "ci/", "docs"):
            t = t.replace(f"{q}/app/{sub}", f"{q}{E}/{sub}")
    return t


def copy_code():
    if E.exists():
        shutil.rmtree(E)
    E.mkdir(parents=True)
    for src, dst in (("/app/backend", "backend"), ("/app/tests", "tests"), ("/app/docs", "docs")):
        shutil.copytree(src, E / dst, ignore=shutil.ignore_patterns("__pycache__", "*.log", "logs", "node_modules"))
    for d in ("test_reports", "artifacts", ".cleanup-snapshots", "backups", "ci", "db", ".emergent"):
        (E / d).mkdir(exist_ok=True)
    n = 0
    for root in (E / "backend", E / "tests"):
        for p in root.rglob("*.py"):
            t = p.read_text(errors="ignore")
            u = rewrite(t)
            if u != t:
                p.write_text(u)
                n += 1
    lines = []
    for l in (E / "backend/.env").read_text().splitlines():
        k = l.split("=", 1)[0]
        if k == "MONGO_URL":
            l = f'MONGO_URL="mongodb://127.0.0.1:{MPORT}"'
        elif k == "DB_NAME":
            l = 'DB_NAME="audit_mut_scratch"'
        elif k in ("EMERGENT_EMAIL_KEY", "WEBHOOK_CRON_SECRET"):
            l = f"{k}="
        lines.append(l)
    (E / "backend/.env").write_text("\n".join(lines + ["REDIS_MAX_RTT_MS=0", "NIGHTLY_CI_SCHEDULER=disabled"]) + "\n")
    (E / "frontend.env").write_text(f"REACT_APP_BACKEND_URL=http://127.0.0.1:{PORT}\n")
    unset = " ".join(f"-u {k}" for k in EXTERNAL)
    envs = f"MONGO_URL=mongodb://127.0.0.1:{MPORT} DB_NAME=audit_mut_scratch REDIS_MAX_RTT_MS=0 NIGHTLY_CI_SCHEDULER=disabled REACT_APP_BACKEND_URL=http://127.0.0.1:{PORT} PYTHONDONTWRITEBYTECODE=1"
    (E / "run.sh").write_text(f'#!/bin/sh\ncd {E}/backend\nexec env {unset} {envs} "$@"\n')
    (E / "start.sh").write_text(f"""#!/bin/sh
cd {E}/backend
pkill -f "uvicorn server:app --host 127.0.0.1 --port {PORT}" 2>/dev/null
sleep 1
env {unset} {envs} nohup /root/.venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port {PORT} --workers 1 > {E}/server.log 2>&1 &
for i in $(seq 1 90); do
  if curl -s -o /dev/null -w "%{{http_code}}" http://127.0.0.1:{PORT}/api/health 2>/dev/null | grep -q 200; then echo "up after $i s"; exit 0; fi
  sleep 1
done
echo "NOT UP"; tail -20 {E}/server.log
""")
    (E / "fresh.sh").write_text(f"""#!/bin/sh
mongorestore --uri="mongodb://127.0.0.1:{MPORT}" --archive={ARCHIVE} --gzip --nsFrom="test_database.*" --nsTo="audit_mut_scratch.*" --drop --quiet && {E}/start.sh
""")
    for s in ("run.sh", "start.sh", "fresh.sh"):
        os.chmod(E / s, 0o755)
    return n


def mongod():
    subprocess.run(f'pkill -f "mongod --dbpath {E}/db"', shell=True)
    time.sleep(1)
    sh(f"ulimit -n 65536; /usr/bin/mongod --dbpath {E}/db --port {MPORT} --bind_ip 127.0.0.1 --wiredTigerCacheSizeGB 0.25 --fork --logpath {E}/mongod.log")


def main():
    assert MPORT != 27017 and PORT not in (8001, 8002, 8010)
    archive()
    n = copy_code()
    mongod()
    print(sh(f"{E}/fresh.sh", 400).strip(), f"| env{N}: server {PORT}, mongod {MPORT}, rewritten files {n}")


if __name__ == "__main__":
    main()
