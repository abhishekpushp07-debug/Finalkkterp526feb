import { useSyncExternalStore } from "react";

import { call } from "@/src/door";
import type { Catalog, Pinned } from "@/src/pipeline";

/**
 * 5.6 §3 Report Pin. The website is the source: the first list is `catalog.pinned`; after a pin / unpin the list shown is
 * the one the website answered to `PUT /pins` (never a guess before the answer). A fresh catalog (pull to refresh, the
 * next sign-in) brings the website's list again and wins.
 */
type Held = { base: Catalog; pins: Pinned };
let held: Held | null = null;
const listeners = new Set<() => void>();
const subscribe = (fn: () => void) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};

/** The pins to show for this catalog: the website's last `PUT` answer for it, else the catalog's own `pinned`. */
export const pinsOf = (catalog: Catalog, h: Held | null = held): Pinned | null =>
  h && h.base === catalog ? h.pins : (catalog.pinned ?? null);

export function usePins(catalog: Catalog | null): Pinned | null {
  const h = useSyncExternalStore(subscribe, () => held, () => held);
  return catalog ? pinsOf(catalog, h) : null;
}

export const pinIds = (p: Pinned | null) => (p?.reports ?? []).map((r) => r.id);
export const isPinned = (p: Pinned | null, id: string) => pinIds(p).includes(id);

/** The whole new list for `PUT /pins` (the website wants the full list, in Home order): a new pin goes last. */
export const nextPins = (ids: string[], id: string, on: boolean) =>
  on ? (ids.includes(id) ? ids : [...ids, id]) : ids.filter((x) => x !== id);

/** The pins shown on Home: the website's order, never more than its `most`, and never more than 8 (5.6 §3, drawn only). */
export const shownPins = (p: Pinned | null) => (p ? p.reports.slice(0, Math.min(p.most > 0 ? p.most : 8, 8)) : []);

/**
 * Pin or unpin one report. Resolves with the website's refusal line (limit 8, 400 / 403), or null when the new list is in.
 * F-62-1: the guide has no add-one / remove-one call (only the whole list, `PUT /pins`), so the list is read fresh from
 * `GET /pins` first: pins set on the website or another phone since Home loaded are kept, only this one id changes.
 * If that read fails, its line shows and nothing is sent.
 */
export async function setPin(catalog: Catalog, id: string, on: boolean): Promise<string | null> {
  const fresh = await call<Pinned>("/pins");
  if (fresh.kind !== "ok") return fresh.kind === "line" ? fresh.line : null;
  const ids = nextPins(pinIds(fresh.data), id, on);
  const a = await call<Pinned>("/pins", { pins: ids }, undefined, 0, { method: "PUT" });
  if (a.kind === "ok") {
    held = { base: catalog, pins: { most: a.data.most, reports: a.data.reports ?? [] } };
    listeners.forEach((fn) => fn());
    return null;
  }
  return a.kind === "line" ? a.line : null;
}
