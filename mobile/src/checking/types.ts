import type { Kind, Value } from "@/src/report/types";

export type View = "unchecked" | "flagged";
export type Verdict = "checked" | "flagged" | "rejected";

export type TypeCount = { key: string; name: string; count: number };

export type Card = {
  module: string;
  id: string;
  type: string;
  number: string | null;
  date: string | null;
  site: string | null;
  party: string | null;
  amount: number | null;
  remarks: string | null;
  by: string | null;
  at: string | null;
  status: string | null;
  flag_reason: string | null;
  flagged_by: string | null;
  own: boolean;
  can_decide: boolean;
  /** 5.3 §4: written after its own day ("2 din baad likhi"); null otherwise. */
  late?: { days: number; text: string; written_at: string } | null;
};

export type Waiting = { total: number; page: number; limit: number; next: number | null; can_decide: boolean; types: TypeCount[]; entries: Card[] };

export type Fact = { label: string; value: Value; kind: Kind };
export type Line = { item: Value; quantity: Value; unit: Value; rate: Value; amount: Value };
export type Edit = { id: string; at: string; by: string; fields: { field: string; old: unknown; new: unknown }[] };

export type Detail = {
  module: string;
  id: string;
  date: string | null;
  facts: (Fact | string)[];
  lines?: Line[];
  edits?: Edit[];
  own?: boolean;
  status?: string | null;
  can_decide?: boolean;
  read_only?: boolean;
  photos?: string;
  remaining_seconds?: number | null;
  min_review_seconds?: number | null;
  /** 5.6 §2: on a reverse entry, its original entry (the row `_open` shape); else null. */
  original?: { entry: { module: string; id: string }; path: string; title?: string } | null;
};

export type Photo = { id: string; name: string | null; thumb: string; original: string; by?: string | null };
export type PhotoList = { count: number; photos: Photo[]; note?: string };

export type Decided = { ok: true; status: string; message: string } | { ok: false; errors: string[]; wait?: boolean; remaining_seconds?: number };
