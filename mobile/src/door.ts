import { useSyncExternalStore } from "react";

import { forgetKey } from "@/src/keystore";

/** The one Live server every release build uses (D-11); no picker, nothing on the phone can change it. */
export const LIVE_BASE = "https://sitepe.app/api/owner-app/v1";
// Development / Expo preview (`__DEV__`) reads the owner's preview test website from EXPO_PUBLIC_API_BASE; a release build never does.
const BASE = __DEV__ ? process.env.EXPO_PUBLIC_API_BASE : LIVE_BASE;

export type Person = { name: string; owner: boolean };
export type Session = { token: string; person: Person };
export type Answer<T> =
  | { kind: "ok"; data: T }
  | { kind: "line"; line: string; again: boolean; dropped?: boolean; status?: number; detail?: string }
  | { kind: "gone" }
  | { kind: "quiet" };

type Shut = { kind: "gone" } | { kind: "quiet" } | { kind: "line"; line: string; again: boolean };
type Rule = (detail: string, res: Response, address: string) => Shut | "retry" | Promise<Shut>;

let session: Session | null = null;
const listeners = new Set<() => void>();
const waitUntil = new Map<string, number>();
const subscribe = (fn: () => void) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};
const set = (next: Session | null) => {
  session = next;
  listeners.forEach((fn) => fn());
};

export const useSession = () => useSyncExternalStore(subscribe, () => session, () => session);
export const openSession = (next: Session) => set(next);
export const closeSession = () => set(null);

const GONE: Shut = { kind: "gone" };
const unlinked = async () => {
  await forgetKey();
  closeSession();
  return GONE;
};

const RULES: Record<number, Rule> = {
  401: (detail) => (detail === "Unlinked" ? unlinked() : (closeSession(), GONE)),
  403: (detail) => (detail === "Unlinked" ? unlinked() : { kind: "line", line: detail, again: false }),
  423: () => "retry",
  429: (detail, res, address) => {
    // Prepare a Universal book: 429 = two books are already being made (pipeline §9.4): its line, and the owner may try again.
    if (address === "/universal/books") return { kind: "line", line: detail || "Two books are being made. Try again in a moment.", again: true };
    waitUntil.set(address, Date.now() + Number(res.headers.get("Retry-After") ?? 60) * 1000);
    return { kind: "quiet" };
  },
  451: () => (closeSession(), GONE),
  503: (detail) => ({ kind: "line", line: detail || "Thodi der me dobara", again: true }),
};

const fallback = (status: number, detail: string): Shut =>
  // A refusal with no detail (e.g. a bare 404 / 405) still gets a line, never an empty card.
  status >= 500 || !detail ? { kind: "line", line: "This report could not be read", again: true } : { kind: "line", line: detail, again: true };

const pause = (ms: number) => new Promise((done) => setTimeout(done, ms));

const json = (res: Response) => res.json();

type Extra = { headers?: Record<string, string>; timeout?: number; method?: "PUT" | "DELETE" };

export async function call<T>(path: string, body?: object, read: (res: Response) => Promise<unknown> = json, tries = 3, extra: Extra = {}): Promise<Answer<T>> {
  const address = path.split("?")[0];
  if ((waitUntil.get(address) ?? 0) > Date.now()) return { kind: "quiet" };
  const headers: Record<string, string> = { ...(body ? { "Content-Type": "application/json" } : {}), ...extra.headers };
  if (session) headers.Authorization = `Bearer ${session.token}`;
  const stop = new AbortController();
  const timer = extra.timeout ? setTimeout(() => stop.abort(), extra.timeout) : undefined;
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { method: extra.method ?? (body ? "POST" : "GET"), headers, body: body && JSON.stringify(body), cache: "no-store", signal: stop.signal });
  } catch {
    return { kind: "line", line: "Internet nahi hai", again: true, dropped: true };
  } finally {
    clearTimeout(timer);
  }
  if (res.ok) return { kind: "ok", data: (await read(res)) as T };
  const detail = String(((await res.json().catch(() => ({}))) as { detail?: unknown }).detail ?? "");
  const out = await (RULES[res.status] ?? ((d: string) => fallback(res.status, d)))(detail, res, address);
  // A refusal also carries its HTTP status and the raw detail, for screens with their own words (masters: any 409, an empty detail).
  if (out !== "retry") return out.kind === "line" ? { ...out, status: res.status, detail } : out;
  if (tries === 0) return { kind: "line", line: "Thodi der me dobara", again: true };
  await pause(2000);
  return call<T>(path, body, read, tries - 1, extra);
}
