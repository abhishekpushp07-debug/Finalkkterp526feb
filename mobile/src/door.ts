import { useSyncExternalStore } from "react";

import { BRAND } from "@/src/brand";
import { forgetKey } from "@/src/keystore";

const PIPELINE_PATH = "/api/owner-app/v1";
/** The one Live server every release build uses (D-11, read from the brand file, D-22); no picker, nothing on the phone can change it. */
export const LIVE_BASE = `${BRAND.server}${PIPELINE_PATH}`;
// Development / Expo preview (`__DEV__`) reads the owner's preview test website from EXPO_PUBLIC_API_BASE; a release build never does.
const BASE = __DEV__ ? process.env.EXPO_PUBLIC_API_BASE : LIVE_BASE;
/** The website host of that same base: website sign-in calls go to `${HOST}/api/auth/*`. */
export const HOST = (BASE ?? "").replace(/\/api\/owner-app\/v1\/?$/, "");

export type Person = { name: string; owner: boolean };
/** `code`: the company code of a website sign-in (Phase 26); a link-code session has none. */
export type Session = { token: string; person: Person; code?: string };
export type Answer<T> =
  | { kind: "ok"; data: T }
  | { kind: "line"; line: string; again: boolean; dropped?: boolean; status?: number; detail?: string }
  | { kind: "gone" }
  | { kind: "quiet" };

type Shut = { kind: "gone" } | { kind: "quiet" } | { kind: "line"; line: string; again: boolean };
type Rule = (detail: string, res: Response, address: string) => Shut | "retry" | "wait" | Promise<Shut>;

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
    const wait = Number(res.headers.get("Retry-After") ?? 60);
    // A short wait is waited silently and the call continues; a long one keeps this address quiet until then.
    if (wait <= SILENT_WAIT_S) return "wait";
    waitUntil.set(address, Date.now() + wait * 1000);
    return { kind: "quiet" };
  },
  451: () => (closeSession(), GONE),
  // Maintenance: retried after 2 s, 4 s and 8 s, then one calm line with Try again (REQ-219).
  503: () => "retry",
};

const SILENT_WAIT_S = 30;
const QUIET: Answer<never> = { kind: "quiet" };
// REQ-213: report / list reads 20 s, saves 25 s; a job poll passes its own 10 s.
const READ_MS = 20_000;
const SAVE_MS = 25_000;

const fallback = (detail: string): Shut =>
  // A refusal with no detail (e.g. a bare 404 / 405 / an HTML 502) still gets a line, never an empty card. F-55-2: a 5xx
  // that carries the website's own `detail` shows that line (REQ-820), like every other status.
  !detail ? { kind: "line", line: "This report could not be read", again: true } : { kind: "line", line: detail, again: true };

const pause = (ms: number) => new Promise((done) => setTimeout(done, ms));

const json = (res: Response) => res.json();

/** `signal`: the caller's own stop (a newer request for the same screen aborts the older one, REQ-214). */
type Extra = { headers?: Record<string, string>; timeout?: number; method?: "PUT" | "DELETE"; signal?: AbortSignal; reasked?: boolean };

/** F-62-3 (19-CHANGES-5.6 §7, W-53b): a read that meets a passing break (500 / 502 / 504, or a bare 404 with no detail,
 * as when the preview restarts) is asked once more by itself; still broken → the website's line, else this one. */
const BREAK = "Thodi der baad dobara kholiye";
const passing = (status: number, detail: string) => [500, 502, 504].includes(status) || (status === 404 && !detail);

type Flying = { answer: Promise<Answer<unknown>>; users: number; stop: AbortController };
const flying = new Map<string, Flying>();

/** Identical plain GETs started at the same time share one request (REQ-215); the shared one is aborted only when every caller has let go. */
export function call<T>(path: string, body?: object, read: (res: Response) => Promise<unknown> = json, tries = 3, extra: Extra = {}): Promise<Answer<T>> {
  if (body || extra.method || extra.headers || read !== json) return send<T>(path, body, read, tries, extra);
  const key = `${session?.token ?? ""} ${tries} ${extra.timeout ?? ""} ${path}`;
  let shared = flying.get(key);
  // F-36-1: a shared read that every caller already let go of is being aborted; a caller arriving in that same moment
  // (a screen that unmounts and mounts again) must get its own read, not the aborted one's empty answer.
  if (shared?.stop.signal.aborted) shared = undefined;
  if (!shared) {
    const stop = new AbortController();
    const made: Flying = { answer: send<unknown>(path, undefined, json, tries, { timeout: extra.timeout, signal: stop.signal }), users: 0, stop };
    void made.answer.finally(() => flying.get(key) === made && flying.delete(key));
    flying.set(key, made);
    shared = made;
  }
  const one = shared;
  one.users += 1;
  const mine = extra.signal;
  if (!mine) return one.answer as Promise<Answer<T>>;
  return new Promise((done) => {
    const leave = () => {
      one.users -= 1;
      if (one.users <= 0) one.stop.abort();
      done(QUIET);
    };
    if (mine.aborted) return leave();
    mine.addEventListener("abort", leave, { once: true });
    void one.answer.then((a) => {
      mine.removeEventListener("abort", leave);
      done(a as Answer<T>);
    });
  });
}

async function send<T>(path: string, body: object | undefined, read: (res: Response) => Promise<unknown>, tries: number, extra: Extra): Promise<Answer<T>> {
  const address = path.split("?")[0];
  if ((waitUntil.get(address) ?? 0) > Date.now()) return QUIET;
  if (extra.signal?.aborted) return QUIET;
  const headers: Record<string, string> = { ...(body ? { "Content-Type": "application/json" } : {}), ...extra.headers };
  if (session) headers.Authorization = `Bearer ${session.token}`;
  const stop = new AbortController();
  const drop = () => stop.abort();
  extra.signal?.addEventListener("abort", drop, { once: true });
  const timer = setTimeout(drop, extra.timeout ?? (body || extra.method ? SAVE_MS : READ_MS));
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { method: extra.method ?? (body ? "POST" : "GET"), headers, body: body && JSON.stringify(body), cache: "no-store", signal: stop.signal });
    if (res.ok) return { kind: "ok", data: (await read(res)) as T };
  } catch {
    // Aborted by the caller: nothing to draw. No answer or too slow: the offline line (a save resends with the same key).
    if (extra.signal?.aborted) return QUIET;
    return { kind: "line", line: "Internet nahi hai", again: true, dropped: true };
  } finally {
    clearTimeout(timer);
    extra.signal?.removeEventListener("abort", drop);
  }
  const detail = String(((await res.json().catch(() => ({}))) as { detail?: unknown }).detail ?? "");
  if (!body && !extra.method && passing(res.status, detail)) {
    if (extra.reasked || detail.includes(BREAK)) return { kind: "line", line: detail || BREAK, again: true, status: res.status, detail };
    await pause(1000);
    return extra.signal?.aborted ? QUIET : send<T>(path, body, read, tries, { ...extra, reasked: true });
  }
  const out = await (RULES[res.status] ?? fallback)(detail, res, address);
  // A refusal also carries its HTTP status and the raw detail, for screens with their own words (masters: any 409, an empty detail).
  if (out !== "retry" && out !== "wait") return out.kind === "line" ? { ...out, status: res.status, detail } : out;
  if (tries === 0) return out === "wait" ? QUIET : { kind: "line", line: (res.status === 503 && detail) || "Thodi der me dobara", again: true, status: res.status, detail };
  await pause(out === "wait" ? Number(res.headers.get("Retry-After") ?? 1) * 1000 : res.status === 503 ? 2000 * 2 ** (3 - tries) : 2000);
  if (extra.signal?.aborted) return QUIET;
  return send<T>(path, body, read, tries - 1, extra);
}
