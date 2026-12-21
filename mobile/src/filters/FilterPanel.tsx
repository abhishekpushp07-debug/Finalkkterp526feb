import { LinearGradient } from "expo-linear-gradient";
import { CalendarDays, ChevronRight, SlidersHorizontal, X } from "@/src/icons";
import { type ComponentRef, useRef, useState } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, TextInput, View } from "react-native";

import { MultiPicker } from "@/src/filters/MultiPicker";
import { currentOf, eitherMet, idsOf, listExtra, put, resetAll, shownFilters } from "@/src/filters/model";
import { WheelDate } from "@/src/filters/WheelDate";
import { day } from "@/src/format";
import { type Choice, Picker } from "@/src/Picker";
import type { Filter, Params, ReportAnswer } from "@/src/report/types";
import { font, glassFace, radius, space, useTheme } from "@/src/theme";
import { LiquidTabs, Segmented } from "@/src/ui/Bubble";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { Bone } from "@/src/ui/Shimmer";
import { Toggle } from "@/src/ui/Toggle";
import { Txt } from "@/src/ui/Txt";

type Props = {
  filters: Filter[];
  params: Params;
  applied?: ReportAnswer["applied"];
  /** Rows whose choices are still on the way: drawn as a soft skeleton. */
  waiting?: string[];
  focus?: string;
  today?: string;
  /** null = done (the caller closes the panel); a line = the pipeline's refusal, shown under the panel. */
  onApply: (next: Params) => Promise<string | null>;
  onClose: () => void;
  /** D-48 `either`: the line shown on top, and the filters of which one must be set before anything is asked. */
  either?: { line: string; keys: string[] };
};

type Sub = { f: Filter; kind: "multi" | "one" | "date" } | null;

const MANY = 3;

export function FilterPanel({ filters, params, applied, waiting, focus, today, onApply, onClose, either }: Props) {
  const { colors } = useTheme();
  const [draft, setDraft] = useState<Params>(params);
  const [names, setNames] = useState<Record<string, string>>({});
  const [line, setLine] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [sub, setSub] = useState<Sub>(null);
  const scroll = useRef<ComponentRef<typeof ScrollView>>(null);
  const rows = shownFilters(filters);

  const choicesOf = (f: Filter): Choice[] | undefined => (f.list ? undefined : (applied?.choices?.[f.key]?.length ? applied.choices[f.key] : (f.choices ?? [])));
  const nameOf = (f: Filter, id: string) => names[id] ?? choicesOf(f)?.find((c) => c.id === id)?.name;
  const set = (f: Filter, value: string) => setDraft((d) => put(d, f, value));
  const learn = (picked: Choice[]) => setNames((n) => ({ ...n, ...Object.fromEntries(picked.map((c) => [c.id, c.name])) }));

  /** The value in words: the pipeline's own text while unchanged, else the picked names. */
  const said = (f: Filter): string => {
    const value = currentOf(f, draft);
    const given = applied?.filters.find((a) => a.key === f.key);
    if (given && value === currentOf(f, params)) return given.text;
    if (f.kind === "multi") {
      const ids = idsOf(value);
      if (ids.length === 0) return "All";
      const words = ids.map((id) => nameOf(f, id) ?? id);
      return words.slice(0, MANY).join(", ") + (words.length > MANY ? ` +${words.length - MANY} more` : "");
    }
    if (f.kind === "one") return value ? (nameOf(f, value) ?? value) : f.required ? "—" : "All";
    if (f.kind === "date") return value ? (value.startsWith("1900-") ? "Shuru se" : day(value)) : "—"; // R-BUG-655: the website's "from the start" date
    return value || "—";
  };

  const apply = async () => {
    // D-48: no request until one of the `either` filters is set
    if (either && !eitherMet(either.keys, draft)) return setLine(either.line);
    setBusy(true);
    setLine(null);
    const refused = await onApply(draft);
    setBusy(false);
    setLine(refused);
  };

  const control = (f: Filter) => {
    const value = currentOf(f, draft);
    const test = `filter-${f.key}`;
    if (f.kind === "choice") {
      const items = (f.choices ?? []).map((c) => ({ key: c.id, label: c.name }));
      return items.length <= 4 ? (
        <View style={s.bleed}>
          <Segmented testPrefix={test} items={items} value={value} onChange={(k) => set(f, k === value && f.default == null ? "" : k)} />
        </View>
      ) : (
        <View style={s.bleed}>
          <LiquidTabs testPrefix={test} items={items} value={value} onChange={(k) => set(f, k === value && f.default == null ? "" : k)} />
        </View>
      );
    }
    if (f.kind === "flag")
      return (
        <View style={s.flagRow}>
          <Txt v="label" style={s.grow}>
            {f.label}
          </Txt>
          <Toggle testID={test} label={f.label} on={value === "1"} onChange={(on) => set(f, on ? "1" : "0")} />
        </View>
      );
    if (f.kind === "text" || f.kind === "number")
      return (
        <TextInput
          testID={test}
          value={value}
          onChangeText={(t) => set(f, t)}
          keyboardType={f.kind === "number" ? "decimal-pad" : "default"}
          placeholder={f.label}
          placeholderTextColor={colors.muted}
          style={[s.input, { color: colors.onSurface, backgroundColor: colors.surfaceTertiary, borderColor: colors.borderStrong, fontFamily: font("Regular") }]}
        />
      );
    const kind = f.kind === "date" ? "date" : f.kind === "multi" ? "multi" : "one";
    return (
      <View style={s.pickRow}>
        <Press testID={test} onPress={() => setSub({ f, kind })} style={[s.pick, { backgroundColor: colors.surfaceTertiary, borderColor: value ? colors.bubbleRim : colors.borderStrong }]}>
          {kind === "date" ? <CalendarDays size={16} color={colors.teal} /> : null}
          <Txt v="label" lines={1} style={s.grow} testID={`${test}-value`}>
            {said(f)}
          </Txt>
          <ChevronRight size={16} color={colors.muted} />
        </Press>
        {value ? (
          <Press testID={`${test}-clear`} label="Clear" slop={6} onPress={() => set(f, "")} style={[s.clear, { borderColor: colors.rim, backgroundColor: colors.surfaceTertiary }]}>
            <X size={14} color={colors.muted} />
          </Press>
        ) : null}
      </View>
    );
  };

  return (
    <View style={StyleSheet.absoluteFill}>
      <Sheet testID="filter-panel" title="Filters" onClose={onClose} tall>
        <View style={s.fill}>
          <ScrollView ref={scroll} contentContainerStyle={s.body} keyboardShouldPersistTaps="handled">
            {either ? (
              <View testID="filter-panel-either" style={[s.ask, { backgroundColor: colors.brandTertiary, borderColor: colors.bubbleRim }]}>
                <Txt v="label">{either.line}</Txt>
              </View>
            ) : null}
            {rows.map((f) => (
              <View
                key={f.key}
                testID={`filter-row-${f.key}`}
                onLayout={(e) => {
                  if (f.key === focus) scroll.current?.scrollTo({ y: Math.max(0, e.nativeEvent.layout.y - space.md), animated: false });
                }}
                style={[s.row, glassFace(colors, colors.glassLine), f.key === focus && { borderColor: colors.roseRim, borderTopColor: colors.roseRim }]}
              >
                {f.kind !== "flag" ? (
                  <Txt v="caption" muted>
                    {f.label}
                  </Txt>
                ) : null}
                {waiting?.includes(f.key) ? <Bone testID={`filter-${f.key}-waiting`} style={s.bone} /> : control(f)}
              </View>
            ))}
          </ScrollView>
          {line ? (
            <View testID="filter-panel-error" style={[s.line, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
              <Txt v="label" color={colors.roseInk} testID="filter-panel-error-line">
                {line}
              </Txt>
            </View>
          ) : null}
          <View style={s.foot}>
            <Press testID="filter-reset" onPress={() => setDraft(resetAll(filters, draft))} style={[s.side, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]}>
              <ClearGlass />
              <Txt v="label">Reset</Txt>
            </Press>
            <Press testID="filter-cancel" onPress={onClose} style={[s.side, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]}>
              <ClearGlass />
              <Txt v="label">Cancel</Txt>
            </Press>
            <Press testID="filter-apply" squish onPress={busy ? undefined : () => void apply()} style={[s.apply, { borderColor: colors.rim, boxShadow: `0 6px 18px ${colors.bubbleSheenB}, 0 0 14px ${colors.bubbleGlow}` }]}>
              <LiquidFill round={25} />
              {busy ? <ActivityIndicator color={colors.ink} /> : <SlidersHorizontal size={16} color={colors.ink} />}
              <Txt v="card" color={colors.ink}>
                Apply
              </Txt>
            </Press>
          </View>
        </View>
      </Sheet>
      {sub?.kind === "multi" ? (
        <MultiPicker
          testID="multi-picker"
          title={sub.f.label}
          list={sub.f.list}
          choices={choicesOf(sub.f)}
          extra={listExtra(sub.f, filters, draft)}
          picked={idsOf(currentOf(sub.f, draft)).map((id) => ({ id, name: nameOf(sub.f, id) ?? id }))}
          onClose={() => setSub(null)}
          onDone={(picked) => {
            learn(picked);
            set(sub.f, picked.map((c) => c.id).join(","));
            setSub(null);
          }}
        />
      ) : null}
      {sub?.kind === "one" ? (
        <Picker
          testID="filter-picker"
          title={sub.f.label}
          list={sub.f.list}
          choices={choicesOf(sub.f)}
          extra={listExtra(sub.f, filters, draft)}
          onClose={() => setSub(null)}
          onPick={(c) => {
            learn([c]);
            set(sub.f, c.id);
            setSub(null);
          }}
        />
      ) : null}
      {sub?.kind === "date" ? (
        <WheelDate
          testID="wheel-date"
          title={sub.f.label}
          value={currentOf(sub.f, draft) || today || ""}
          onClose={() => setSub(null)}
          onDone={(iso) => {
            set(sub.f, iso);
            setSub(null);
          }}
        />
      ) : null}
    </View>
  );
}

/** A clear glass pill's light: a soft bright top fading down. */
function ClearGlass() {
  const { colors } = useTheme();
  return <LinearGradient pointerEvents="none" colors={[colors.rimSoft, "transparent"]} end={{ x: 0.5, y: 0.8 }} style={[StyleSheet.absoluteFill, s.round]} />;
}

const s = StyleSheet.create({
  fill: { flex: 1 },
  body: { paddingHorizontal: space.lg, paddingBottom: space.md, gap: space.md },
  bone: { height: 44, borderRadius: radius.pill },
  row: { borderRadius: radius.md, borderWidth: 1, padding: 14, gap: space.sm, overflow: "hidden" },
  bleed: { marginHorizontal: -14 },
  grow: { flex: 1 },
  flagRow: { flexDirection: "row", alignItems: "center", gap: space.md, minHeight: 36 },
  input: { height: 44, borderRadius: radius.pill, borderWidth: 1, paddingHorizontal: space.lg, fontSize: 15, outlineWidth: 0 },
  pickRow: { flexDirection: "row", alignItems: "center", gap: space.sm },
  pick: { flex: 1, height: 44, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  clear: { width: 36, height: 36, borderRadius: 18, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  ask: { borderRadius: radius.md, borderWidth: 1, padding: space.md },
  line: { marginHorizontal: space.lg, marginTop: space.sm, borderRadius: radius.sm, borderWidth: 1, padding: space.md },
  foot: { flexDirection: "row", gap: space.sm, paddingHorizontal: space.lg, paddingTop: space.md },
  side: { flex: 1, height: 50, borderRadius: 25, borderWidth: 1, alignItems: "center", justifyContent: "center", overflow: "hidden" },
  apply: { flex: 1.6, height: 50, borderRadius: 25, borderWidth: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm, overflow: "hidden" },
  round: { borderRadius: 25 },
});
