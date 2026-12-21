/**
 * Phase 83 REQ-1324: the catalogue and the Home count answers kept in memory for the person's session only (never on
 * disk). The 2-minute PIN lock keeps them (the same person comes back to the same Home at once, then it is asked again);
 * a sign-out, a refused session or another person clears them.
 */
const KEPT = new Set(["/catalog", "/checking?limit=1"]);
const kept = new Map<string, unknown>();
let who = "";
let locking = false;

/** Called by the PIN lock just before the session closes: the next clear is skipped once. */
export const lockKeep = () => void (locking = true);

/** Called whenever the session ends (the root's forget list). */
export function forgetCache() {
  if (locking) return void (locking = false);
  kept.clear();
  who = "";
}

/** The kept answer of `path` for this person, if any (another person → everything kept is dropped first). */
export function cachedOf<T>(person: string, path: string): T | undefined {
  if (person !== who) {
    kept.clear();
    who = person;
  }
  return KEPT.has(path) ? (kept.get(path) as T | undefined) : undefined;
}

export const keepCache = (path: string, data: unknown) => void (KEPT.has(path) && kept.set(path, data));
