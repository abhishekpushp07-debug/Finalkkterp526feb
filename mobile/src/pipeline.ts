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
export type UniversalOptions = { company: string; books: Book[]; chapters: { key: string; title: string }[] };

export type Master = { key: string; name: string; can: { add?: boolean } };
export type Masters = { order: string[]; masters: Master[] };

export type Open = { token: string; person: { name: string; owner: boolean } };
export type Linked = { device_key: string };

export const GUIDE = "5.0.1";
export const PIPELINE = "owner-app/v1";
