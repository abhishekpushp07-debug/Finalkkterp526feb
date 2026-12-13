# Test-audit learnings (13 Dec 2026)
- The pod has only 8 GB memory and 2 CPUs (cgroup), not the 62 GB / 16 cores that `free`/`nproc` show.
- Running 4 disposable environments (4 extra mongod + 4 extra servers + tests) next to preview made the whole pod restart twice (07:22, 08:22). Preview came back on its own and no data was lost (objects 124,938 -> 125,185, all companies present), but in-flight requests were dropped.
- Rule from now: at most ONE disposable environment at a time, mongod with --wiredTigerCacheSizeGB 0.25.
- Never restore a scratch copy into the preview mongod: its soft open-files limit is 1024 and the preview DB alone holds about 900 files; the extra copy made mongod panic ("Too many open files") and restart.
- /tmp loses most files on a pod restart; keep results and scripts in /app/memory/test_audit (small files only, no database files under /app).
- /root shares the 9.8 GB volume with /data/db (96% full); never put big files in /root.
