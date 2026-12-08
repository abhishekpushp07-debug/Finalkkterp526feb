# AGENTS.md: SitePe rules for every coding agent

## Owner's words (never edit)
> "simplicity first: minimum code, any overengineering shows at a glance"

> "question every single big picture abstraction, and ruthlessly cut the number of branches and LOC by 2-4x. have extreme simplicity, strictly typed code, discriminated unions, and look up ai linting rules"

> "Always work in small and perfect pockets. Work in a way such that editing or working in a packet will not effect or disturb another packsts. Do not rush. Give your best. Be very, very sensitive to what we have already built. We have done great work. We are at the last phase of our application platform, so be very, very sensitive. Remember, we are building the world's lightest, most efficient, more importantly, most powerful, ultra-capable platform for my needs, and that must be perfect."

## Writing code
1. Minimum code. Delete before you add. A touched file ends the same size or smaller unless the feature truly needs more.
2. Question every abstraction. No helper, class, layer, flag or option used once or "for later". No wrapper around a single call.
3. Fewer branches. A lookup table (dict / list of rows) instead of an if/elif chain; return early; nesting depth 3 at most.
4. Strict types. Python: hints on every new or changed function; shapes as `TypedDict` / Pydantic models; variants as discriminated unions (`kind: Literal[...]` + `Annotated[Union[...], Field(discriminator="kind")]`), never loose dicts with optional keys. JS: JSDoc `@typedef` for shapes passed between components; variants carry a `kind` and are rendered from one map per kind.
5. No defensive code for cases that cannot happen. Validate only at the edges (request input, external APIs).
6. No comments by default; one short line at most. Docstrings one line.
7. Dead code is deleted, never parked as `_retired_*` (git keeps history).
8. Limits, checked by the lean check: function 50 lines, complexity 10, depth 3, params 5 (Python) / 4 (JS).

## Changing what exists (last phase: be very sensitive)
- One module per pocket. Never touch another pocket's files.
- Same behaviour, proven: snapshot the outputs before, the same snapshot must be identical after (numbers, screens, rights, audit, history).
- A feature that looks useless or duplicated: tell the owner first, remove only after his yes.
- Proof tools (read-only): `cd backend && PYTHONHASHSEED=0 python tools/parity.py <module> <label>` (every GET route, every user) and `python tools/ui_parity.py <label>` (screen text + test ids); compare with `--diff`. Snapshots live in `memory/parity/`.
- Preview only; the owner publishes.

## Lean check (run before saying done)
`python3 /app/scripts/lean_check.py --base <commit at pocket start> <files...>`
Runs `backend/ruff.lean.toml` and `frontend/eslint.lean.config.mjs` on each file now and at the base commit. It fails if any file got longer or gained lint findings. Old files are a ratchet: findings only go down.
