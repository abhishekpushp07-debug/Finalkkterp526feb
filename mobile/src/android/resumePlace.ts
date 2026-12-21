/**
 * Phase 83 REQ-1325: the list place (first visible item + pixels into it) of the screen last scrolled, kept in memory
 * only. When the app locks after > 2 min away it is armed for that screen; after the PIN the same screen takes it once.
 */
import { lockKeep } from "@/src/android/sessionCache";

type Place = { key: string; index: number; into: number };
let last: Place | null = null;
let armed: Place | null = null;

export const notePlace = (key: string, index: number, into: number) => void (last = { key, index, into });

/** At the lock: arm the last place only if it belongs to the screen being kept (`key` = its path without the query); the
 * session's kept answers stay too (REQ-1324). */
export function armPlace(key: string) {
  armed = last && last.key === key ? last : null;
  lockKeep();
}

/** The armed place for this screen, once. */
export function takePlace(key: string): { index: number; into: number } | null {
  if (!armed || armed.key !== key) return null;
  const { index, into } = armed;
  armed = null;
  return { index, into };
}
