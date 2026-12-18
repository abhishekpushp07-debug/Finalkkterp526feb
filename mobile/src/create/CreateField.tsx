import { CalendarDays, ChevronDown, X } from "@/src/icons";
import { useEffect, useState } from "react";
import { StyleSheet, TextInput, View } from "react-native";

import { type CField, type Option, type Values, listExtra, nameKey, optionQuery, srcOf, typedOk } from "@/src/create/model";
import { call } from "@/src/door";
import { MultiPicker } from "@/src/filters/MultiPicker";
import { WheelDate } from "@/src/filters/WheelDate";
import { day } from "@/src/format";
import { type Choice, Picker } from "@/src/Picker";
import { useShell } from "@/src/shell";
import { font, radius, space, useTheme } from "@/src/theme";
import { Segmented } from "@/src/ui/Bubble";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { Press } from "@/src/ui/Press";
import { Toggle } from "@/src/ui/Toggle";
import { Txt } from "@/src/ui/Txt";

export type BoxProps = { form: string; field: CField; value: unknown; values: Values; names: Record<string, string>; test: string; onChange: (v: unknown, picked?: Option[]) => void };

const text = (v: unknown) => (v === null || v === undefined ? "" : String(v));

/** The box's name, "zaroori" and the website's `about` (its own words). */
export function Head({ field, test }: { field: CField; test: string }) {
  const { colors } = useTheme();
  return (
    <View style={s.head}>
      <Txt v="label">{field.label}</Txt>
      {field.required ? (
        <Txt v="caption" color={colors.roseInk} testID={`${test}-required`}>
          zaroori
        </Txt>
      ) : null}
    </View>
  );
}

/** One Create box, its input chosen by the website's `kind` (REQ-903). Lines are drawn by `Lines`. */
export function CreateField(p: BoxProps) {
  const { field, value, test, onChange } = p;
  if (field.kind === "flag")
    return (
      <View style={[s.row, s.flag]}>
        <View style={s.grow}>
          <Head field={field} test={test} />
        </View>
        <Toggle testID={test} label={field.label} on={value === true} onChange={(on) => onChange(on)} />
      </View>
    );
  if (field.kind === "choice" && (field.choices?.length ?? 0) <= 3)
    return (
      <View style={s.row}>
        <Head field={field} test={test} />
        <Segmented testPrefix={test} items={(field.choices ?? []).map((c) => ({ key: c.id, label: c.name }))} value={text(value)} onChange={(k) => onChange(k)} />
      </View>
    );
  if (field.kind === "money" || field.kind === "number" || field.kind === "text") return <TypeBox {...p} />;
  return <PickBox {...p} />;
}

/** Text, money and number: typed exactly; money / number open the number keypad and take only a number's characters. */
function TypeBox({ field, value, test, onChange }: BoxProps) {
  const { colors } = useTheme();
  const [focus, setFocus] = useState(false);
  const numeric = field.kind !== "text";
  return (
    <View style={s.row}>
      <Head field={field} test={test} />
      <TextInput
        testID={test}
        accessibilityLabel={field.label}
        value={text(value)}
        onChangeText={(t) => (!numeric || typedOk(field, t) ? onChange(t) : undefined)}
        onFocus={() => setFocus(true)}
        onBlur={() => setFocus(false)}
        keyboardType={numeric ? "decimal-pad" : "default"}
        inputMode={numeric ? "decimal" : "text"}
        maxLength={field.kind === "text" ? 500 : 18}
        placeholder={field.about || (field.kind === "money" ? "₹" : "")}
        placeholderTextColor={colors.muted}
        style={[s.box, s.input, numeric && s.money, { backgroundColor: colors.surfaceTertiary, color: colors.onSurface, fontFamily: font(numeric ? "Medium" : "Regular") }, focus ? { borderColor: colors.teal, boxShadow: `0 0 0 3px ${colors.bubbleGlow}` } : { borderColor: colors.borderStrong }]}
      />
    </View>
  );
}

/** Date, global list, the form's own list, a long choice: a tap opens the wheel / picker in the top overlay. */
function PickBox(p: BoxProps) {
  const { field, value, names, test, onChange } = p;
  const { colors } = useTheme();
  // The overlay draws outside the shell, so the server's day is read here (never the phone clock)
  const { version } = useShell();
  const today = version.kind === "ok" ? version.data.server_day : "";
  const many = Array.isArray(value);
  const nm = (id: string) => names[nameKey(srcOf(field), id)];
  const named = useListName(field, many || nm(text(value)) ? null : text(value));
  const shown = named ?? (field.kind === "date" ? (value ? day(text(value)) : "Aaj (website ki tareekh)") : many ? (value as string[]).map((id) => nm(id) ?? id).join(", ") : nm(text(value)) ?? field.choices?.find((c) => c.id === value)?.name ?? text(value));
  return (
    <View style={s.row}>
      <Head field={field} test={test} />
      <View style={[s.box, s.pick, { backgroundColor: colors.surfaceTertiary, borderColor: value ? colors.bubbleRim : colors.borderStrong }]}>
        <Press testID={test} label={field.label} onPress={() => showOverlay(<Opened {...p} today={today} />)} style={s.tap}>
          <Txt v="label" lines={1} style={s.grow} muted={!value}>
            {shown || "Chuniye"}
          </Txt>
          {field.kind === "date" ? <CalendarDays size={16} color={colors.muted} /> : <ChevronDown size={16} color={colors.muted} />}
        </Press>
        {value && !field.required ? (
          <Press testID={`${test}-clear`} label="Clear" slop={8} onPress={() => onChange(many ? [] : null)} style={s.clear}>
            <X size={15} color={colors.muted} />
          </Press>
        ) : null}
      </View>
    </View>
  );
}

/** The opened chooser: the server's day for a date (never the phone clock), the list / options for the rest. */
function Opened({ form, field, value, values, names, test, onChange, today }: BoxProps & { today: string }) {
  const options = useOptions(form, field.kind === "option" ? (field.option ?? null) : null, optionQuery(values));
  const done = (v: unknown, picked?: Option[]) => {
    hideOverlay();
    onChange(v, picked);
  };
  if (field.kind === "date") return <WheelDate testID={`${test}-wheel`} title={field.label} value={text(value) || today} onClose={hideOverlay} onDone={(iso) => done(iso)} />;
  const list = field.kind === "list" ? (field.list ?? null) : null;
  const choices: Choice[] | undefined = field.kind === "choice" ? field.choices : options?.map((o) => ({ id: o.id, name: o.text ?? o.name }));
  const full = (c: Choice[]) => c.map((x) => ({ ...(options?.find((o) => o.id === x.id) ?? { id: x.id, name: x.name }), src: srcOf(field) }));
  if ((field.most ?? 1) > 1) {
    const picked = (Array.isArray(value) ? value : []).map((id: string) => ({ id, name: names[nameKey(srcOf(field), id)] ?? id }));
    return <MultiPicker testID={`${test}-picker`} title={field.label} list={list} choices={choices} extra={listExtra(field, values)} picked={picked} onClose={hideOverlay} onDone={(c) => done(c.map((x) => x.id), full(c))} />;
  }
  if (field.kind === "option" && !options) return <Picker testID={`${test}-picker`} title={field.label} choices={[]} onClose={hideOverlay} onPick={() => undefined} />;
  return <Picker testID={`${test}-picker`} title={field.label} list={list} choices={choices} extra={listExtra(field, values)} onClose={hideOverlay} onPick={(c) => done(c.id, full([c]))} />;
}

/** A list box filled by a 07-CREATE rule (e.g. party type from the payment type) shows the list's own name for that id. */
function useListName(field: CField, id: string | null): string | null {
  const [name, setName] = useState<{ id: string; name: string } | null>(null);
  const list = field.kind === "list" && id ? field.list : null;
  useEffect(() => {
    if (!list || !id) return;
    let live = true;
    void call<{ items: Option[] }>(`/lists/${list}?search=&limit=50`).then((a) => {
      const hit = a.kind === "ok" ? a.data.items.find((x) => x.id === id) : undefined;
      if (live && hit) setName({ id, name: hit.name });
    });
    return () => {
      live = false;
    };
  }, [list, id]);
  return name && name.id === id ? name.name : null;
}

/** `GET /create/{type}/options/{name}?…` (with the boxes the list rests on), read when the picker opens (REQ-906). */
function useOptions(form: string, name: string | null, query: string): Option[] | null {
  const [got, setGot] = useState<{ for: string; items: Option[] } | null>(null);
  const at = `/create/${form}/options/${name}${query}`;
  useEffect(() => {
    if (!name) return;
    let live = true;
    void call<{ options: Option[] }>(at).then((a) => live && setGot({ for: at, items: a.kind === "ok" ? a.data.options : [] }));
    return () => {
      live = false;
    };
  }, [at, name]);
  return got && got.for === at ? got.items : null;
}

const s = StyleSheet.create({
  row: { gap: 6 },
  flag: { flexDirection: "row", alignItems: "center", gap: space.md, minHeight: 48 },
  head: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  box: { minHeight: 50, borderRadius: radius.md, borderWidth: 1, paddingHorizontal: space.lg },
  pick: { flexDirection: "row", alignItems: "center", paddingHorizontal: 0 },
  tap: { flex: 1, minHeight: 48, flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  clear: { width: 44, height: 48, alignItems: "center", justifyContent: "center" },
  input: { fontSize: 15, outlineWidth: 0, outlineStyle: "none" as never },
  money: { fontSize: 18, fontVariant: ["tabular-nums"] },
});
