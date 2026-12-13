import { useEffect, useState } from "react";

import { type Choice } from "@/src/Picker";
import { call } from "@/src/door";
import type { Filter } from "@/src/report/types";

export type Field = { key: string; type: string; required: boolean; choices: string[] | null; about: string };
export type Can = { see?: boolean; add?: boolean; change?: boolean; delete?: boolean; status?: boolean };
export type MasterDef = {
  key: string;
  name: string;
  step: number;
  need: string[];
  website_place: string;
  paging: string;
  search: boolean;
  filters: string[];
  can: Can;
  fields: Field[];
  delete_means: string | null;
};
export type MastersAnswer = { order: string[]; masters: MasterDef[] };
export type Row = Record<string, unknown> & { id: string; stamp: string | null; status?: string };
export type RowsAnswer = { rows: Row[]; next: string | null; total: number | null; can: Can };
export type Saved = { ok: boolean; message?: string; errors?: string[] };

/** Masters in the pipeline's `order` first (Unit → Item Category → Service → Item → Party), then the rest as given (REQ-176). */
export const ordered = (m: MastersAnswer) => [
  ...m.order.flatMap((k) => m.masters.filter((x) => x.key === k)),
  ...m.masters.filter((x) => !m.order.includes(x.key)),
];

/**
 * Where a field's choices come from. The pipeline names no list for `*_id` fields, so each is read from the global list or the master
 * that holds those rows (`value` = which row word the field keeps; default the row id).
 */
type Source = { list: string } | { master: string; value?: string };
const SOURCES: Record<string, Source> = {
  site_id: { list: "sites" },
  current_site_id: { list: "sites" },
  assigned_site_id: { list: "sites" },
  party_id: { list: "parties" },
  owner_party_id: { list: "parties" },
  party_type: { list: "party-types" },
  category_id: { list: "item-categories" },
  item_category_ids: { list: "item-categories" },
  unit_id: { master: "unit" },
  base_unit_id: { master: "unit" },
  unit_ids: { master: "unit" },
  project_id: { master: "project" },
  unit: { master: "unit", value: "name" },
  hsn_code: { master: "hsn-code", value: "code" },
};
export const sourceOf = (master: string, key: string): Source | null => (key === "parent_id" ? { master } : (SOURCES[key] ?? null));

/** The row's own words for its line: name (or vehicle no. / code / bank) and a second word (code / symbol / account). */
export const rowName = (r: Row) => String(r.name ?? r.vehicle_no ?? r.site_name ?? r.bank_name ?? r.code ?? r.id);
export const rowSub = (r: Row) => [r.code, r.symbol, r.account_no, r.party_name, r.description].find((v) => typeof v === "string" && v) as string | undefined;
export const isOn = (r: Row) => !r.status || r.status === "active";

/** Choices from another master's rows (e.g. Units for an Item), read once per form. */
export function useMasterChoices(master: string | null, value = "id") {
  const [choices, setChoices] = useState<Choice[] | undefined>(undefined);
  useEffect(() => {
    if (!master) return;
    let live = true;
    void call<RowsAnswer>(`/masters/${master}?limit=200`).then((a) => {
      if (live && a.kind === "ok") setChoices(a.data.rows.filter(isOn).map((r) => ({ id: String(r[value] ?? r.id), name: rowName(r) })));
    });
    return () => {
      live = false;
    };
  }, [master, value]);
  return choices;
}

const label = (key: string) => key.replace(/_id$/, "").replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());

/** A master list's own filters (its filter parity table) as Phase 4 panel rows. */
export function listFilters(def: MasterDef): Filter[] {
  return def.filters.map((key): Filter => {
    const src = sourceOf(def.key, key);
    const base = { key, label: label(key), required: false, hidden: false, default: null, list: null, choices: null };
    if (key === "include_inactive") return { ...base, kind: "flag" };
    if (key === "sort_dir") return { ...base, kind: "choice", choices: [{ id: "asc", name: "A → Z" }, { id: "desc", name: "Z → A" }] };
    if (src && "list" in src) return { ...base, kind: "one", list: src.list };
    return { ...base, kind: "text" };
  });
}
