import Constants from "expo-constants";
import { Platform } from "react-native";

import { storage } from "@/src/utils/storage";

/** Phase 85 REQ-1361: the "Naya kya hai" lines for phases 64–84 — bump NEWS with the lines when a new version brings news. */
export const NEWS = `${Constants.expoConfig?.version ?? "1"}·phase-85`;

export const LINES = [
  "Cards saaf: har card pe naam, ek bada figure aur ek chhoti line.",
  "Har card tap = uske saare figures; › wale card aage poori report kholte hain.",
  "Upar filter chips (× se hatao) aur Hisse — lambi report mein seedha us hisse pe.",
  "Naye glass switch: Cards | Table, दिखाओ ke nazariye, Light / Dark.",
  "Chhoti khushiyan: subah-shaam ka salaam, Checking khaali hone pe jashn.",
  "Android: sahi Back, \"Internet nahi hai\" patti, PIN ke baad wahi jagah, halka aur tez app.",
  "Light theme mein naya glass — saaf, gehra aur padhne mein aasaan.",
];

/** REQ-1362: only the last-seen version is kept on the phone (no business data). */
const KEY = "news_seen";

/**
 * Due when the last-seen version differs. A phone with none yet (first install, or the update that brings this sheet)
 * sees it once. The web preview is a fresh install in every browser, so there "none yet" starts as seen: it shows only
 * on a real version change (a stored older version), and Settings → Madad opens it any time.
 */
export async function newsDue(): Promise<boolean> {
  const seen = await storage.getItem(KEY, null);
  if (seen === null && Platform.OS === "web") newsSeen();
  return seen !== NEWS && !(seen === null && Platform.OS === "web");
}

export function newsSeen() {
  void storage.setItem(KEY, NEWS);
}
