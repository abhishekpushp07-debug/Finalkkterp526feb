import type { Filter, Params } from "@/src/report/types";

export type Version = {
  pipeline: string;
  guide_version: string;
  server_day: string;
  person: { name: string; owner: boolean; super_admin: boolean };
  /** 5.4 §6 (D-50): the company this person is signed in to; `closes_at` = the day it closes (an Owner's close request). */
  company?: { name: string; code: string; closes_at: string | null } | null;
};

export type Report = {
  id: string;
  name: string;
  group: string;
  level_of: string | null;
  /** 5.5.1 §6.3: on a दिखाओ roop, the report it is a roop of (sent with the roop's line in groups / more / dikhao). */
  form_of?: string | null;
  about: string;
  available: boolean;
  filters: Filter[];
  files: string[];
  /** 5.4 §3 (D-48): one of these filters must be set before the report is asked (Party Transactions: party_types / parties). */
  either?: string[];
  /** 5.1.0: this report's other views ("दिखाओ"), each a full report entry; only the ones this person may see. */
  dikhao?: Report[];
};
export type Group = { key: string; name: string; reports: Report[] };
export type HomeLine = { n: number; report: string | null; name: string; available: boolean; query: Params; also: { name: string; query: Params }[] };
/** 5.2.0 `naye` line: like a Home line; `form_of` = a view shown alone (this person may see the view, not its report). */
export type NayeLine = { report: string; name: string; form_of?: string | null };
/** 5.5 §1: a group's `box` = the Home heading it sits under ("Naye reports" for the first 7, "Aur kaam ki reports" for the 30). */
export type Naye = { name: string; story?: { place: number; name: string; group: string } | null; groups: { key: string; name: string; box?: string | null; reports: NayeLine[] }[] };
/** 5.4 §4 (D-49): the person's role may see no report at all: the website's two lines for the calm empty state. */
export type CatalogEmpty = { text: string; fix?: string | null };
export type Catalog = { groups: Group[]; home: { key: string; name: string; reports: HomeLine[] }[]; more: Group[]; naye?: Naye | null; empty?: CatalogEmpty | null; pinned?: Pinned | null };

/** 5.6 §3: this person's own pinned reports (`catalog.pinned`, `GET` / `PUT /pins`), in the pin order, at most `most`. */
export type Pinned = { most: number; reports: Report[] };

export type CheckingCount = { total: number; types: { key: string; name: string; count: number }[] };

export type Book = { key: string; title: string; sections: string[] };
export type Chapter = { key: string; title: string; about: string; pages_of: string };
export type BookState = Record<string, unknown> & { sections: string[]; order: string[] };
export type SavedView = { id: string; name: string; state: BookState; saved_by?: string; saved_at?: string };
export type MonthlyBook = { id: string; month: string; period: string; prepared: string };
export type UniversalOptions = {
  company: string;
  books: Book[];
  chapters: Chapter[];
  compare: { key: string; label: string }[];
  period: { from: string; to: string };
  views: SavedView[];
  monthly: { books: MonthlyBook[] };
  pickers: Record<string, string>;
  empty_state: BookState;
};

export type Master = { key: string; name: string; can: { add?: boolean } };
export type Masters = { order: string[]; masters: Master[] };

export type Open = { token: string; person: { name: string; owner: boolean } };
export type Linked = { device_key: string };

export const GUIDE = "5.6.0";

/** D-41: `a` is a newer minor / patch of `b` with the same major (e.g. 5.3.0 over 5.2.0). */
export function newerMinor(a: string, b: string): boolean {
  const [x, y] = [a, b].map((v) => v.split(".").map((n) => Number(n) || 0));
  if (x[0] !== y[0]) return false;
  for (let i = 1; i < 3; i++) if ((x[i] ?? 0) !== (y[i] ?? 0)) return (x[i] ?? 0) > (y[i] ?? 0);
  return false;
}
export const PIPELINE = "owner-app/v1";

/** Phase 39 pocket 1: "5.3.0" → [5, 3, 0]; a part that is not a number counts as 0; no text → null. */
export function partsOf(v: string | null | undefined): [number, number, number] | null {
  if (!v || typeof v !== "string") return null;
  const [a, b, c] = v.split(".").map((n) => Number(n) || 0);
  return [a ?? 0, b ?? 0, c ?? 0];
}

/** D-43: the website speaks a different major guide (e.g. 6.0.0 over 5.x) or a different pipeline → "Naya app chahiye".
 * A missing answer or missing fields keep the app working as today; a same-major newer minor only shows the dot (D-41). */
export function needsNewApp(v: { pipeline?: string | null; guide_version?: string | null } | null | undefined, guide = GUIDE): boolean {
  if (!v) return false;
  if (v.pipeline && v.pipeline !== PIPELINE) return true;
  const [mine, theirs] = [partsOf(guide), partsOf(v.guide_version)];
  return !!mine && !!theirs && mine[0] !== theirs[0];
}
