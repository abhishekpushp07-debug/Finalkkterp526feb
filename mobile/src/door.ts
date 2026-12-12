import { useSyncExternalStore } from "react";

import { forgetKey } from "@/src/keystore";

const BASE = process.env.EXPO_PUBLIC_API_BASE;

export type Person = { name: string; owner: boolean };
export type Session = { token: string; person: Person };
export type Answer<T> =
  | { kind: "ok"; data: T }
  | { kind: "line"; line: string; again: boolean }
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
  429: (_, res, address) => {
    waitUntil.set(address, Date.now() + Number(res.headers.get("Retry-After") ?? 60) * 1000);
    return { kind: "quiet" };
  },
  451: () => (closeSession(), GONE),
  503: (detail) => ({ kind: "line", line: detail || "Thodi der me dobara", again: true }),
};

const fallback = (status: number, detail: string): Shut =>
  status >= 500 ? { kind: "line", line: "This report could not be read", again: true } : { kind: "line", line: detail, again: true };

const pause = (ms: number) => new Promise((done) => setTimeout(done, ms));

const json = (res: Response) => res.json();

export async function call<T>(path: string, body?: object, read: (res: Response) => Promise<unknown> = json, tries = 3): Promise<Answer<T>> {
  const address = path.split("?")[0];
  if ((waitUntil.get(address) ?? 0) > Date.now()) return { kind: "quiet" };
  const headers: Record<string, string> = body ? { "Content-Type": "application/json" } : {};
  if (session) headers.Authorization = `Bearer ${session.token}`;
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { method: body ? "POST" : "GET", headers, body: body && JSON.stringify(body), cache: "no-store" });
  } catch {
    return { kind: "line", line: "Internet nahi hai", again: true };
  }
  if (res.ok) return { kind: "ok", data: (await read(res)) as T };
  const detail = String(((await res.json().catch(() => ({}))) as { detail?: unknown }).detail ?? "");
  const out = await (RULES[res.status] ?? ((d: string) => fallback(res.status, d)))(detail, res, address);
  if (out !== "retry") return out;
  if (tries === 0) return { kind: "line", line: "Thodi der me dobara", again: true };
  await pause(2000);
  return call<T>(path, body, read, tries - 1);
}
