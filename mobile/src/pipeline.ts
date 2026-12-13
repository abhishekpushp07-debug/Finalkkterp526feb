import type { Filter, Params } from "@/src/report/types";

export type Version = {
  pipeline: string;
  guide_version: string;
  server_day: string;
  person: { name: string; owner: boolean; super_admin: boolean };
};

export type Report = { id: string; name: string; group: string; level_of: string | null; about: string; available: boolean; filters: Filter[]; files: string[] };
export type Group = { key: string; name: string; reports: Report[] };
export type HomeLine = { n: number; report: string | null; name: string; available: boolean; query: Params; also: { name: string; query: Params }[] };
export type Catalog = { groups: Group[]; home: { key: string; name: string; reports: HomeLine[] }[]; more: Group[] };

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

export const GUIDE = "5.0.1";
export const PIPELINE = "owner-app/v1";
