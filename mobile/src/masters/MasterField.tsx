import { CalendarDays, ChevronDown, X } from "@/src/icons";
import { useState } from "react";
import { StyleSheet, TextInput, View } from "react-native";

import { MultiPicker } from "@/src/filters/MultiPicker";
import { WheelDate } from "@/src/filters/WheelDate";
import { day } from "@/src/format";
import { type Choice, Picker } from "@/src/Picker";
import { type Field, sourceOf, useMasterChoices } from "@/src/masters/data";
import { useShell } from "@/src/shell";
import { font, radius, space, useTheme } from "@/src/theme";
import { Segmented } from "@/src/ui/Bubble";
import { Press } from "@/src/ui/Press";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { Toggle } from "@/src/ui/Toggle";
import { Txt } from "@/src/ui/Txt";

type Props = { master: string; field: Field; value: unknown; names: Record<string, string>; errors: string[]; missing?: boolean; onChange: (v: unknown, picked?: Choice[]) => void };

const isDate = (f: Field) => /(_date|_at)$/.test(f.key);
const text = (v: unknown) => (v === null || v === undefined ? "" : String(v));

/** One master form field, its input chosen by the field's kind; list-backed fields open the Picker (REQ-179, REQ-180). */
export function MasterField({ master, field, value, names, errors, missing, onChange }: Props) {
  // Business dates come from the server (server_day), never the phone clock (REQ-218).
  const { version } = useShell();
  const today = version.kind === "ok" ? version.data.server_day : "";
  const { colors } = useTheme();
  const [focus, setFocus] = useState(false);
  const src = sourceOf(master, field.key);
  const many = field.type === "array";
  const test = `master-field-${field.key}`;
  const head = (
    <View style={s.head}>
      <Txt v="caption" color={colors.onSurfaceSecondary}>{field.about || field.key}</Txt>
      {field.required ? (
        <Txt v="caption" color={colors.roseInk} testID={`${test}-required`}>
          zaroori
        </Txt>
      ) : null}
    </View>
  );
  // After a refusal, an empty required box gets a soft rose rim so the owner sees which one is missing (no rule of our own).
  const empty = value === undefined || value === null || value === "" || (Array.isArray(value) && value.length === 0);
  const rose = missing && field.required && empty ? { borderColor: colors.roseInk, boxShadow: `0 0 0 3px ${colors.roseGlass}` } : null;
  const glow = focus ? { borderColor: colors.teal, boxShadow: `0 0 0 3px ${colors.bubbleGlow}` } : (rose ?? { borderColor: colors.borderStrong });
  const under = errors.length ? (
    <Txt v="caption" color={colors.roseInk} testID={`${test}-error`}>
      {errors.join(" · ")}
    </Txt>
  ) : null;

  if (field.type === "boolean")
    return (
      <View style={[s.row, s.flag]}>
        <View style={s.grow}>{head}</View>
        <Toggle testID={test} label={field.about} on={value === true} onChange={(on) => onChange(on)} />
      </View>
    );

  if (field.choices?.length)
    return (
      <View style={s.row}>
        {head}
        <Segmented testPrefix={test} items={field.choices.map((c) => ({ key: c, label: c }))} value={text(value)} onChange={(k) => onChange(k === value && !field.required ? null : k)} />
        {under}
      </View>
    );

  if (src || isDate(field)) {
    const ids = many ? (Array.isArray(value) ? value.map(String) : []) : [];
    const shown = many ? ids.map((id) => names[id] ?? id).join(", ") : isDate(field) && value ? day(text(value)) : (names[text(value)] ?? text(value));
    // Pickers open in the app's top overlay, so no card or scroll view clips them.
    const open = () =>
      showOverlay(
        isDate(field) ? (
          <WheelDate
            testID={`${test}-wheel`}
            title={field.about}
            value={text(value) || today}
            onClose={hideOverlay}
            onDone={(iso) => {
              hideOverlay();
              onChange(iso);
            }}
          />
        ) : (
          <ChoicePicker
            testID={`${test}-picker`}
            master={master}
            field={field}
            picked={ids.map((id) => ({ id, name: names[id] ?? id }))}
            onDone={(picked) => {
              hideOverlay();
              onChange(many ? picked.map((c) => c.id) : (picked[0]?.id ?? null), picked);
            }}
          />
        ),
      );
    return (
      <View style={s.row}>
        {head}
        <View style={[s.box, s.pick, { backgroundColor: colors.surfaceTertiary }, value ? { borderColor: colors.bubbleRim } : (rose ?? { borderColor: colors.borderStrong })]}>
          <Press testID={test} onPress={open} style={s.tap}>
            <Txt v="label" lines={1} style={s.grow} muted={!shown}>
              {shown || "Chuniye"}
            </Txt>
            {isDate(field) ? <CalendarDays size={16} color={colors.muted} /> : <ChevronDown size={16} color={colors.muted} />}
          </Press>
          {value && !field.required ? (
            <Press testID={`${test}-clear`} label="Clear" slop={8} onPress={() => onChange(many ? [] : null)} style={s.clear}>
              <X size={15} color={colors.muted} />
            </Press>
          ) : null}
        </View>
        {under}
      </View>
    );
  }

  const numeric = field.type === "number" || field.type === "integer";
  return (
    <View style={s.row}>
      {head}
      <TextInput
        testID={test}
        accessibilityLabel={field.about || field.key}
        value={text(value)}
        onChangeText={(t) => onChange(t)}
        onFocus={() => setFocus(true)}
        onBlur={() => setFocus(false)}
        keyboardType={numeric ? "decimal-pad" : "default"}
        placeholder={field.about}
        placeholderTextColor={colors.muted}
        style={[s.box, s.input, { backgroundColor: colors.surfaceTertiary, color: colors.onSurface, fontFamily: font("Regular") }, glow]}
      />
      {under}
    </View>
  );
}

/** The Picker (one) or MultiPicker (many) on the field's global list, or on another master's rows. */
function ChoicePicker({ master, field, picked, onDone, testID }: { master: string; field: Field; picked: Choice[]; onDone: (picked: Choice[]) => void; testID: string }) {
  const src = sourceOf(master, field.key);
  const list = src && "list" in src ? src.list : null;
  const from = src && "master" in src ? src : null;
  const choices = useMasterChoices(from ? from.master : null, from?.value);
  if (from && !choices) return <Picker testID={testID} title={field.about} choices={[]} onClose={hideOverlay} onPick={() => undefined} />;
  return field.type === "array" ? (
    <MultiPicker testID={testID} title={field.about} list={list} choices={choices} picked={picked} onClose={hideOverlay} onDone={onDone} />
  ) : (
    <Picker testID={testID} title={field.about} list={list} choices={choices} onClose={hideOverlay} onPick={(c) => onDone([c])} />
  );
}

const s = StyleSheet.create({
  row: { gap: 6 },
  flag: { flexDirection: "row", alignItems: "center", gap: space.md, minHeight: 48 },
  head: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  box: { minHeight: 48, borderRadius: radius.md, borderWidth: 1, paddingHorizontal: space.lg },
  pick: { flexDirection: "row", alignItems: "center", paddingHorizontal: 0 },
  tap: { flex: 1, minHeight: 46, flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  clear: { width: 40, height: 46, alignItems: "center", justifyContent: "center" },
  input: { fontSize: 15, outlineWidth: 0, outlineStyle: "none" as never },
});
