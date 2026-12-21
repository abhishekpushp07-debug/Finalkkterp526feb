/** Phase 81 REQ-1280: the greeting by the phone's hour — 4–12 Suprabhat, 12–16 Shubh dopahar, 16–20 Shubh sandhya, 20–4 Shubh ratri. */
export function greetingOf(hour: number): string {
  if (hour >= 4 && hour < 12) return "Suprabhat";
  if (hour >= 12 && hour < 16) return "Shubh dopahar";
  if (hour >= 16 && hour < 20) return "Shubh sandhya";
  return "Shubh ratri";
}

/** "Suprabhat, Ramesh" — the name is the website's (profile / sign-in answer); none → the greeting alone. */
export const greetLine = (hour: number, name: string) => (name.trim() ? `${greetingOf(hour)}, ${name.trim()}` : greetingOf(hour));

/** Phase 81 REQ-1281: what is remembered per company (no count is kept — only "was there pending" and the website day of the last cheer). */
export type Seen = { had: boolean; done: string | null };

/** Cheer once: the website's pending count is 0 now, it was above 0 when last seen, and not yet cheered on this website day. */
export const shouldCheer = (seen: Seen, total: number, day: string) => total === 0 && seen.had && seen.done !== day;

export const nextSeen = (seen: Seen, total: number, day: string): Seen => ({ had: total > 0, done: shouldCheer(seen, total, day) ? day : seen.done });
