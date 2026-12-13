import type { Row } from "@/src/masters/data";

/** The pipeline's own lines for a stale stamp (409) and a master that is gone (404). */
export const CHANGED = "Kisi ne badal diya — dobara kholiye";
export const GONE = "Yeh master ab list me nahi hai — list dobara kholiye";

/** The row a change form opens with (memory only), and "the list must be read again" after a save or a 409 / 404. */
export const held: { row: Row | null; stale: boolean } = { row: null, stale: false };
export const forgetHeld = () => {
  held.row = null;
  held.stale = false;
};
