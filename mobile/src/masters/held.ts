import type { Row } from "@/src/masters/data";

/** The pipeline's own lines for a stale stamp (409) and a master that is gone (404). */
export const CHANGED = "Kisi ne badal diya — dobara kholiye";
export const GONE = "Yeh master ab list me nahi hai — list dobara kholiye";
/** A masters refusal with no detail of its own. */
export const NOT_SAVED = "This change could not be saved";

type Refusal = { line: string; status?: number; detail?: string };
/** Any 409 (whatever its words) or 404 means the row must be read again; an empty detail gets the masters wording. */
export const staleOf = (a: Refusal) => a.status === 409 || a.status === 404 || a.line === CHANGED || a.line === GONE;
export const lineOf = (a: Refusal) => (a.status !== undefined && a.status < 500 && !a.detail ? NOT_SAVED : a.line);

/** The row a change form opens with (memory only), and "the list must be read again" after a save or a 409 / 404. */
export const held: { row: Row | null; stale: boolean } = { row: null, stale: false };
export const forgetHeld = () => {
  held.row = null;
  held.stale = false;
};
