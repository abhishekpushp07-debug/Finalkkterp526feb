import * as Linking from "expo-linking";

/**
 * F-62-2: a report address opened before sign-in (a web preview link `/report/<id>?p=…`, a cold-start link) is kept
 * here, in memory only, and opened once after the PIN, when the shell has its catalog. Only `/report/<id>` addresses are
 * kept; a report the catalog does not list shows the screen's own clean line ("Yeh report abhi aapki list me nahi hai").
 */
let wanted: string | null = null;

/** The `/report/<id>` part (with its query) of an address, else null. */
export function reportPath(url: string | null): string | null {
  if (!url) return null;
  const m = /^(?:[a-z][a-z0-9+.-]*:\/\/[^/]*)?(\/report\/[A-Za-z0-9._-]+(?:\?[^#]*)?)/.exec(url);
  return m ? m[1] : null;
}

/** Keep the address the app was opened with, if it is a report (called once, before sign-in). */
export async function keepOpenedWith(): Promise<void> {
  const path = reportPath(await Linking.getInitialURL());
  if (path) wanted = path;
}

/** The kept report address, given once (then forgotten). */
export function takeWanted(): string | null {
  const w = wanted;
  wanted = null;
  return w;
}
