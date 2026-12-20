export type Kind = "money2" | "money" | "count" | "qty" | "number" | "pct" | "date" | "datetime" | "month" | "text";
export type Tone = "navy" | "teal" | "blue" | "green" | "purple" | "rose" | "gold" | "slate";
export type Value = string | number | boolean | null;
export type Params = Record<string, string | number | boolean>;

export type Open = { report: string; params: Params; title?: string };
export type EntryOpen = { entry: { module: string; id: string }; path: string; title?: string };
export type RowOpen = Open | EntryOpen;

export type Tile = {
  label: string;
  value: Value;
  kind: Kind;
  tone?: Tone;
  sub?: string;
  open?: Open | null;
  key?: string;
  role?: "info" | "sum";
  lock?: boolean;
  on?: boolean;
  /** Phase 76 REQ-1180: the website's hero hint for a tile (else the first money tile is the hero). */
  hero?: boolean;
};

/** 5.3 §3 `above`: this column draws the named column under its own value (D-45). */
export type Column = { key: string; label: string; kind: Kind; above?: string | null; hero?: boolean };
export type Row = Record<string, unknown> & { _open?: RowOpen | null };
export type Page = {
  offset?: number;
  limit: number;
  total?: number;
  more: boolean;
  search?: string;
  table?: string;
  after?: string | { before_time: string; before_id: string } | null;
};

export type Block =
  | { type: "heading"; text: string }
  | { type: "headline"; label: string; value: Value; kind: Kind; sub?: string }
  | { type: "tiles"; title?: string; items: Tile[]; open?: Open | null; role?: Tile["role"]; note?: string }
  | { type: "table"; title?: string; name?: string; columns: Column[]; rows: Row[]; total?: Row | null; note?: string; page?: Page; open?: Open | null }
  | { type: "facts"; title?: string; items: [string, string][] }
  | { type: "bullets"; items: string[] }
  | { type: "note"; text: string }
  | { type: "bars"; title?: string; kind: Kind; rows: { label: string; value: number | null; tone?: Tone }[] }
  | { type: "donut"; title?: string; kind: Kind; slices: { label: string; value: number | null; tone?: Tone }[] }
  | { type: "columns"; title?: string; kind: Kind; categories: string[]; series: { name: string; values: (number | null)[]; tone?: Tone }[] }
  | { type: "file"; title: string; about?: string; format: string; path: string; params: Params };

export type TableBlock = Extract<Block, { type: "table" }>;

export type Entity = { key: string; title: string; subtitle?: string; tag?: string; blocks: Block[] };

export type Filter = {
  key: string;
  label: string;
  kind: string;
  list: string | null;
  required: boolean;
  hidden: boolean;
  about?: string;
  choices?: { id: string; name: string }[] | null;
  default?: string | number | boolean | null;
};

export type ReportAnswer = {
  report: { id: string; name: string; group: string; level_of: string | null };
  applied: {
    filters: { key: string; label: string; text: string }[];
    period: { kind: string; text: string; from?: string | null; to?: string | null } | null;
    choices: Record<string, { id: string; name: string }[]>;
  };
  levels: string[];
  title?: string;
  tagline?: string;
  blocks: Block[];
  entities?: Entity[];
  entity_label?: string;
};

export type CheckAnswer = {
  ok: boolean;
  error: string | null;
  nothing_to_compare?: boolean;
  checks: { name: string; ok: boolean; left: Value; right: Value }[];
};

export type ListPage = { items: { id: string; name: string }[]; next: string | null; total: number };
