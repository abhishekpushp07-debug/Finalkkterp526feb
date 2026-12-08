# Lean Context in this Emergent project (SitePe / KKT ERP)

Owner asked (2026-12-03): every agent working on this project follows `SKILL.md` in this folder.

- Setup: `mkdir -p ~/.lean && cp /app/memory/product/lean-context/ctx.py ~/.lean/` then `sys.path.insert(0, os.path.expanduser("~/.lean")); from ctx import *`.
- Tool names here: shell = execute_bash, read slices = view_file with view_range, search = grep / glob_files. No ToolSearch select rule for builtin tools.
- PII here: user phones, PINs, company codes and party names live in Mongo. Print DB samples through `mask()`; never echo PINs/tokens beyond what a test needs.
- Quality floor wins over tokens: the project golden rules (small isolated pockets, testing_agent before claiming a fix) stay first.
- ctx.py checked in this pod (2026-12-03): see CHANGELOG entry "Lean Context skill saved".
- Owner 2026-12-08: skill is ALWAYS ON in every chat (no need to ask). /home/claude does not exist in this pod, so the lean dir is ~/.lean (/root/.lean).
- End every noisy shell command with `| head -c 3000` (or use `run()`); one script for N items; never re-read a file already read.
- ctx.py rechecked 2026-12-08: cap, peek, show, mask, unmask, poll, run, note, changed, keep all import and work.

