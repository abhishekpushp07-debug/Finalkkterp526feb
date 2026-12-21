import AsyncStorage from "@react-native-async-storage/async-storage";

import { nextSeen, type Seen, shouldCheer } from "@/src/delight/greeting";

/** Phase 81 REQ-1281: per company, on this phone: only "was there pending" + the website day of the last cheer (no count). */
const keyOf = (company: string) => `delight81.cheer.${company || "-"}`;
let queue: Promise<unknown> = Promise.resolve();

async function read(company: string): Promise<Seen> {
  try {
    const raw = await AsyncStorage.getItem(keyOf(company));
    const v = raw ? (JSON.parse(raw) as Partial<Seen>) : {};
    return { had: v.had === true, done: typeof v.done === "string" ? v.done : null };
  } catch {
    return { had: false, done: null };
  }
}

/** Resolves true once when the website's pending count has just become 0 (one at a time, so two answers never both cheer). */
export function judge(company: string, total: number, day: string): Promise<boolean> {
  const next = queue.then(async () => {
    const seen = await read(company);
    await AsyncStorage.setItem(keyOf(company), JSON.stringify(nextSeen(seen, total, day))).catch(() => undefined);
    return shouldCheer(seen, total, day);
  });
  queue = next.catch(() => false);
  return next.catch(() => false);
}
