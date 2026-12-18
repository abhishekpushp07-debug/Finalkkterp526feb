import { useRef, useState } from "react";

import { type Answer, call } from "@/src/door";
import { type CForm, type Jaanch, type Option, type Saved, type Values, fillFrom, nameKey, startValues, valuesOf, warningOf } from "@/src/create/model";
import { freshKey, sendChange } from "@/src/save";

type Check = { answer: Jaanch | null; sig: string; busy: boolean; line: string | null };
type Done = { busy: boolean; unsent: boolean; line: string | null; saved: Saved | null; refused: Saved | null };
const NO_CHECK: Check = { answer: null, sig: "", busy: false, line: null };
const NOT_DONE: Done = { busy: false, unsent: false, line: null, saved: null, refused: null };

const lineOf = <T,>(a: Answer<T>) => (a.kind === "line" ? a.line : a.kind === "quiet" ? "Thodi der me dobara" : null);

/**
 * One Create form's state (REQ-908..921): values typed as they are, Jaanch on the current values, Save only after an `ok`
 * Jaanch of exactly these values, one save key per form (same key for a resend after no answer, a new form a new key).
 */
export function useCreate(form: CForm) {
  const [values, setValues] = useState<Values>(() => startValues(form.fields));
  const [names, setNames] = useState<Record<string, string>>({});
  const [check, setCheck] = useState<Check>(NO_CHECK);
  const [done, setDone] = useState<Done>(NOT_DONE);
  const key = useRef(freshKey());
  const sending = useRef(false);
  const body = valuesOf(form.fields, values);
  const sig = JSON.stringify(body);
  const fresh = check.answer?.ok === true && check.sig === sig;

  const set = (k: string, v: unknown, picked?: Option[]) => {
    const fill = picked?.length === 1 ? fillFrom(form.key, k, picked[0]) : {};
    setValues((was) => ({ ...was, [k]: v, ...fill }));
    if (picked?.length) setNames((was) => ({ ...was, ...Object.fromEntries(picked.map((o) => [nameKey(o.src, o.id), o.text ?? o.name])) }));
    if (!done.unsent) setDone((d) => ({ ...d, refused: null, line: null }));
  };

  const jaanch = async (over?: Values) => {
    const v = over ? valuesOf(form.fields, over) : body;
    setCheck({ ...NO_CHECK, busy: true });
    const a = await call<Jaanch>(`/create/${form.key}/jaanch`, { values: v });
    setCheck(a.kind === "ok" ? { answer: a.data, sig: JSON.stringify(v), busy: false, line: null } : { ...NO_CHECK, line: lineOf(a) });
  };

  /** "Phir bhi save": the warning's own box (`confirm_duplicate`) true, then Jaanch again (REQ-912). */
  const confirm = () => {
    const box = (check.answer && warningOf(check.answer)?.confirm_box) || "confirm_duplicate";
    const next = { ...values, [box]: true };
    setValues(next);
    void jaanch(next);
  };

  const save = async () => {
    if (sending.current || !fresh) return;
    sending.current = true;
    setDone({ ...NOT_DONE, busy: true });
    const a = await sendChange<Saved>(`/create/${form.key}`, { values: body }, key.current);
    sending.current = false;
    if (a.kind === "gone") return setDone(NOT_DONE);
    const unsent = a.kind === "line" && !!a.dropped;
    // One key = one save: a resend after no answer keeps it; any answer means the next try is a new save.
    if (!unsent) key.current = freshKey();
    if (a.kind === "ok" && a.data.ok) return setDone({ ...NOT_DONE, saved: a.data });
    setDone({ ...NOT_DONE, unsent, line: lineOf(a), refused: a.kind === "ok" ? a.data : null });
  };

  /** A new empty form after a save: new values, a new save key (REQ-919). */
  const again = () => {
    key.current = freshKey();
    setValues(startValues(form.fields));
    setNames({});
    setCheck(NO_CHECK);
    setDone(NOT_DONE);
  };
  return { values, names, check, done, fresh, set, jaanch: () => void jaanch(), confirm, save: () => void save(), again, key };
}
