/**
 * Phase 63: the Create engine's pure part. Every box, rule and figure comes from the website
 * (01-PIPELINE.md §11, 07-CREATE.md); the app adds nothing and never computes money.
 */
export type When = { field: string; in?: string[]; not_in?: string[] };
export type CField = {
  key: string;
  label: string;
  kind: "money" | "number" | "date" | "list" | "option" | "choice" | "lines" | "flag" | "text";
  required?: boolean;
  about?: string;
  default?: unknown;
  option?: string;
  list?: string;
  choices?: { id: string; name: string }[];
  when?: When | When[] | null;
  most?: number;
  columns?: CField[];
};
export type CType = { key: string; name: string; about?: string };
export type CForm = { key: string; name: string; about?: string; fields: CField[]; photos?: { most: number } };
export type Shown = { label: string; value: unknown; kind?: string };
export type Warning = { code?: string; message: string; matches?: unknown[]; confirm_box?: string };
export type Jaanch = { ok: boolean; errors?: string[]; preview?: Shown[]; warning?: Warning | null; warnings?: Warning[]; mode?: string; note?: string };
export type Saved = { ok: boolean; entry?: { type: string; id: string; number: string; module: string; checking?: string }; message?: string; errors?: string[]; warning?: Warning | null; warnings?: Warning[] };
export type Values = Record<string, unknown>;
export type Option = { id: string; name: string; text?: string; src?: string; party_type?: string; balance?: number; unit?: string; units?: string[] };

const blank = (v: unknown) => v === undefined || v === null || v === "" || (Array.isArray(v) && v.length === 0);

/** `when`: one rule or a list (all must hold); `in` = the box's value is one of them, `not_in` = it is not. */
export function shownIf(f: CField, values: Values): boolean {
  const rules = !f.when ? [] : Array.isArray(f.when) ? f.when : [f.when];
  return rules.every((r) => {
    const v = values[r.field] == null ? "" : String(values[r.field]);
    if (r.in) return r.in.includes(v);
    if (r.not_in) return !r.not_in.includes(v);
    return true;
  });
}

/** A new form's values: the website's `default`s; `"today"` stays empty (the server puts its own day). */
export const startValues = (fields: CField[]): Values =>
  Object.fromEntries(fields.filter((f) => f.default !== null && f.default !== undefined && f.default !== "today" && f.kind !== "lines").map((f) => [f.key, f.default]));

/** One typed value as the website wants it: money / number as a number exactly as typed (no rounding), the rest as is. */
function sent(f: CField, v: unknown): unknown {
  if ((f.kind === "money" || f.kind === "number") && typeof v === "string") return Number(v.replace(/,/g, "").trim());
  if (f.kind === "lines" && Array.isArray(v)) return v.map((line) => valuesOf(f.columns ?? [], line as Values));
  return v;
}

/** The `values` for Jaanch / Save: only shown boxes (REQ-905), blanks left out, numbers as numbers. */
export function valuesOf(fields: CField[], values: Values): Values {
  const out: Values = {};
  for (const f of fields) {
    const v = values[f.key];
    if (!shownIf(f, values) || blank(v)) continue;
    out[f.key] = sent(f, v);
  }
  return out;
}

/** A money / number box accepts only what a number can be: digits, one dot, two decimals for money (the app rounds nothing). */
export const typedOk = (f: CField, t: string) => (f.kind === "money" ? /^\d*(\.\d{0,2})?$/ : /^-?\d*(\.\d*)?$/).test(t.replace(/,/g, ""));

/**
 * 07-CREATE.md's own "pick sets another box" rules, and only these: Bill `bill_type` / Payment `payment_type` → `party_type`
 * (the option's `party_type`, party picked again); Payment staff slip → type Staff Salary + the slip's own balance.
 */
export function fillFrom(form: string, key: string, item: Option): Values {
  if ((form === "bill" && key === "bill_type") || (form === "payment" && key === "payment_type"))
    return item.party_type ? { party_type: item.party_type, party_id: null } : {};
  if (form === "payment" && key === "source_salary_slip_id")
    return { payment_type: "staff_salary", ...(typeof item.balance === "number" ? { amount: String(item.balance) } : {}) };
  if (key === "item_id" && (item.unit || item.units?.length)) return { unit: item.unit ?? item.units?.[0] };
  return {};
}

/** The query an `options/{name}` list needs: the boxes it rests on (`party_id`, `site_id`, `party_type`) when filled. */
export function optionQuery(values: Values): string {
  const q = ["party_id", "site_id", "party_type"].filter((k) => !blank(values[k])).map((k) => `${k}=${encodeURIComponent(String(values[k]))}`);
  return q.length ? `?${q.join("&")}` : "";
}

/** The global list's filter: parties of the chosen party type only (07-CREATE.md "filter type = party_type"). */
export const listExtra = (f: CField, values: Values) => (f.list === "parties" && !blank(values.party_type) ? `type=${encodeURIComponent(String(values.party_type))}` : "");

/** The warning to show: the guide's `warning`, or the first of `warnings[]`. */
export const warningOf = (a: Jaanch | Saved): Warning | null => a.warning ?? a.warnings?.[0] ?? null;

/** Where a box's names come from (its option / list), so the same id in two lists never shares a name. */
export const srcOf = (f: CField) => f.option ?? f.list ?? f.key;
export const nameKey = (src: string | undefined, id: string) => `${src ?? ""}|${id}`;

/** Something typed or picked (for "Form chhod dein?"). */
export const filled = (fields: CField[], values: Values) => fields.some((f) => !blank(values[f.key]) && values[f.key] !== f.default);
