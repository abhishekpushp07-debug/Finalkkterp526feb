import { useLocalSearchParams, useRouter } from "expo-router";
import { Save } from "@/src/icons";
import { useRef, useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useOnline } from "@/src/checking/online";
import { type Field, type MasterDef, type MastersAnswer, type Row, type Saved, ordered } from "@/src/masters/data";
import { MasterField } from "@/src/masters/MasterField";
import { held, GONE, lineOf, markStale, staleOf } from "@/src/masters/held";
import { askPlus } from "@/src/PlusSheet";
import { freshKey, sendChange } from "@/src/save";
import { useLoad } from "@/src/shell";
import { radius, space, useTheme, gutter } from "@/src/theme";
import { Frame, useHeadHeight } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { toast } from "@/src/ui/Toast";
import { Txt } from "@/src/ui/Txt";

/** Add / change one master, the form built only from its `fields` (REQ-179, REQ-181..183, REQ-186..191). */
export default function MasterForm() {
  const { key, id, plus } = useLocalSearchParams<{ key: string; id?: string; plus?: string }>();
  const [masters, again] = useLoad<MastersAnswer>("/masters");
  const def = masters.kind === "ok" ? masters.data.masters.find((m) => m.key === key) : undefined;
  const row = id ? held.row : null;
  if (!def) {
    return (
      <Frame testID="master-form" title="Master" back>
        {masters.kind === "line" ? <Problem testID="master-form-error" line={masters.line} onAgain={again} /> : <ActivityIndicator />}
      </Frame>
    );
  }
  if (id && (!row || row.id !== id)) {
    return (
      <Frame testID="master-form" title={def.name} back>
        <Problem testID="master-form-error" line={GONE} />
      </Frame>
    );
  }
  const needs = masters.kind === "ok" ? def.need.map((k) => ordered(masters.data).find((m) => m.key === k)?.name ?? k) : [];
  return <Form def={def} row={row} plus={plus === "1"} needs={needs} />;
}

const blank = (v: unknown) => v === undefined || v === null || v === "" || (Array.isArray(v) && v.length === 0);

/** Form values → the save body: numbers as numbers; an add sends only what is filled, a change the full form. */
function bodyOf(fields: Field[], values: Record<string, unknown>, full: boolean) {
  const out: Record<string, unknown> = {};
  for (const f of fields) {
    const v = values[f.key];
    if (blank(v)) {
      if (full) out[f.key] = f.type === "array" ? [] : null;
      continue;
    }
    out[f.key] = (f.type === "number" || f.type === "integer") && typeof v === "string" ? Number(v.replace(/,/g, "")) : v;
  }
  return out;
}

function Form({ def, row, plus, needs }: { def: MasterDef; row: Row | null; plus: boolean; needs: string[] }) {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const head = useHeadHeight();
  const { colors } = useTheme();
  const online = useOnline();
  // A new key each time the form opens; a resend after no answer keeps it (REQ-181, REQ-186).
  const key = useRef(freshKey());
  // `category` (the name) goes with the picked `category_id`, so it is not typed separately.
  const fields = def.fields.filter(
    (f) => !(f.type === "array" && !["item_category_ids", "unit_ids"].includes(f.key)) && f.type !== "object" && !(f.key === "category" && def.fields.some((x) => x.key === "category_id")),
  );
  const [values, setValues] = useState<Record<string, unknown>>(() => (row ? Object.fromEntries(def.fields.map((f) => [f.key, row[f.key]])) : {}));
  // The picked row's own names for its ids (e.g. `category` for `category_id`), so a change form shows names, not ids.
  const [names, setNames] = useState<Record<string, string>>(() => (row && typeof row.category_id === "string" && typeof row.category === "string" ? { [row.category_id]: row.category } : {}));
  const [lines, setLines] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [unsent, setUnsent] = useState(false);
  const [refused, setRefused] = useState(false);

  const set = (f: Field, v: unknown, picked?: { id: string; name: string }[]) => {
    setValues((was) => ({ ...was, [f.key]: v, ...(f.key === "category_id" && def.fields.some((x) => x.key === "category") ? { category: picked?.[0]?.name ?? null } : {}) }));
    if (picked?.length) setNames((was) => ({ ...was, ...Object.fromEntries(picked.map((c) => [c.id, c.name])) }));
  };

  // Double-tap guard (REQ-217): a second tap while the first is still sending does nothing.
  const sending = useRef(false);
  const save = () => {
    if (sending.current) return;
    sending.current = true;
    void saveOnce().finally(() => (sending.current = false));
  };
  const saveOnce = async () => {
    if (busy || !online) return;
    setBusy(true);
    setLines([]);
    const a = row
      ? await sendChange<Saved>(`/masters/${def.key}/${row.id}`, { values: { ...Object.fromEntries(def.fields.map((f) => [f.key, row[f.key]])), ...bodyOf(fields, values, true) }, stamp: row.stamp }, key.current, "PUT")
      : await sendChange<Saved>(`/masters/${def.key}`, { values: bodyOf(fields, values, false) }, key.current);
    setBusy(false);
    if (a.kind === "gone") return;
    if (a.kind === "quiet") return setLines(["Thodi der me dobara"]);
    // One key = one change: a new key after any answer, the same one only for a resend after no answer.
    if (!(a.kind === "line" && a.dropped)) key.current = freshKey();
    if (a.kind === "line") {
      setUnsent(!!a.dropped);
      setLines([lineOf(a)]);
      // 409: the row changed elsewhere → back to the list, which reads it again with its fresh stamp; 404: the list is read again.
      if (staleOf(a)) markStale();
      return;
    }
    setUnsent(false);
    setRefused(!a.data.ok);
    if (!a.data.ok) return setLines(a.data.errors ?? []);
    markStale();
    toast(a.data.message ?? "");
    router.back();
    if (plus) askPlus();
  };

  const errorsOf = (f: Field) => lines.filter((l) => l.toLowerCase().includes(f.key.toLowerCase()) || (!!f.about && l.toLowerCase().includes(f.about.toLowerCase())));
  const loose = lines.filter((l) => !fields.some((f) => errorsOf(f).includes(l)));

  return (
    <Frame testID="master-form" title={row ? `${def.name} · badlo` : `${def.name} · naya`} sub={def.website_place} back fixed>
      <KeyboardAwareScrollView bottomOffset={96} contentContainerStyle={{ paddingTop: head + space.md, paddingBottom: insets.bottom + space.xxl, paddingHorizontal: gutter, gap: space.md }}>
        {needs.length && !row ? (
          <Txt v="small" muted testID="master-form-need">{`Pehle chahiye: ${needs.join(", ")}`}</Txt>
        ) : null}
        <GlassCard testID="master-form-card" style={s.card}>
          {fields.map((f) => (
            <MasterField key={f.key} master={def.key} field={f} value={values[f.key]} names={names} errors={errorsOf(f)} missing={refused} onChange={(v, picked) => set(f, v, picked)} />
          ))}
        </GlassCard>
        {loose.length ? (
          <View testID="master-form-lines" style={[s.lines, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
            {loose.map((l) => (
              <Txt key={l} v="label" color={colors.roseInk}>
                {l}
              </Txt>
            ))}
          </View>
        ) : null}
        {!online ? (
          <Txt v="label" color={colors.roseInk} testID="master-form-offline">
            Internet nahi hai
          </Txt>
        ) : null}
        <Press squish
          testID="master-form-save"
          onPress={!online || busy ? undefined : () => void save()}
          style={[s.save, { backgroundColor: colors.border, borderColor: colors.rim, boxShadow: online ? `0 8px 22px ${colors.bubbleGlow}` : undefined }]}
        >
          {online ? <LiquidFill round={27} /> : null}
          {busy ? <ActivityIndicator color={colors.ink} /> : <Save size={18} color={colors.ink} />}
          <Txt v="card" color={colors.ink}>
            {unsent ? "Dobara bhejo" : "Save"}
          </Txt>
        </Press>
      </KeyboardAwareScrollView>
    </Frame>
  );
}

const s = StyleSheet.create({
  card: { padding: space.lg, gap: space.lg },
  lines: { borderRadius: radius.md, borderWidth: 1, padding: space.md, gap: 4 },
  save: { height: 54, borderRadius: 27, borderWidth: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm, overflow: "hidden" },
});
