import type { Block, Params } from "@/src/report/types";

/**
 * Phase 66 (REQ-981, 982, 986; D-31): where a website `open` leads on this phone. Every kind the guide names is handled.
 * The params and paths are carried exactly as the website sent them; the app adds nothing of its own.
 * - report (+ params, incl. the ledger views wallet-ledger / bank-book / ledger): only a report this phone's catalog lists
 * - entry `{entry: {module, id}, path: "/entries/…"}`: the entry screen (`GET {path}`)
 * - checking entry `{checking: {module, id}}` or an entry whose path is `/checking/…`: the same entry, read-only
 * - master row `{master: {key, id}}`: that master's list
 * Anything else (a website page path, a report the catalog does not list, a new kind): "unknown". The caller then shows
 * "Yeh rasta abhi phone par nahi hai" and stays on the report.
 */
export type Target =
  | { kind: "report"; report: string; params: Params; title?: string }
  | { kind: "entry" | "checking"; path: string; title?: string }
  | { kind: "master"; key: string; id: string; title?: string }
  | { kind: "unknown" };

export const NOT_ON_PHONE = "Yeh rasta abhi phone par nahi hai";
type Ref = { module?: unknown; id?: unknown; key?: unknown };
const word = (x: unknown): x is string => typeof x === "string" && x.length > 0;
const plain = (x: unknown): x is Record<string, unknown> => !!x && typeof x === "object" && !Array.isArray(x);

function entryOf(o: Record<string, unknown>): Target | null {
  const ref = (plain(o.checking) ? o.checking : plain(o.entry) ? o.entry : null) as Ref | null;
  if (!ref || !word(ref.module) || !word(ref.id)) return null;
  const title = word(o.title) ? o.title : undefined;
  if (plain(o.checking) || (word(o.path) && o.path.startsWith("/checking/"))) return { kind: "checking", path: `/entries/${ref.module}/${ref.id}`, title };
  return word(o.path) && o.path.startsWith("/entries/") ? { kind: "entry", path: o.path, title } : null;
}

export function targetOf(open: unknown, listed: (id: string) => boolean): Target {
  if (!plain(open)) return { kind: "unknown" };
  if (word(open.report)) {
    const params = plain(open.params) ? (open.params as Params) : {};
    return listed(open.report) ? { kind: "report", report: open.report, params, title: word(open.title) ? open.title : undefined } : { kind: "unknown" };
  }
  const m = plain(open.master) ? (open.master as Ref) : null;
  if (m && word(m.key) && word(m.id)) return { kind: "master", key: m.key, id: m.id, title: word(open.title) ? open.title : undefined };
  return entryOf(open) ?? { kind: "unknown" };
}

/** A card shows a chevron (and drills on tap) only when its website open leads somewhere on this phone. */
export const opensHere = (open: unknown, listed: (id: string) => boolean) => !!open && targetOf(open, listed).kind !== "unknown";

/** REQ-988: how many cards of this answer open somewhere on this phone (tiles, whole tiles blocks and table rows). */
export function openCount(answer: { blocks: Block[]; entities?: { blocks: Block[] }[] | null }, listed: (id: string) => boolean) {
  const one = (b: Block) => {
    if (b.type === "tiles") return opensHere(b.open, listed) ? 1 : b.items.filter((t) => !t.lock && opensHere(t.open, listed)).length;
    return b.type === "table" ? b.rows.filter((r) => opensHere(r._open, listed)).length : 0;
  };
  return [answer, ...(answer.entities ?? [])].reduce((n, e) => n + e.blocks.reduce((m, b) => m + one(b), 0), 0);
}
