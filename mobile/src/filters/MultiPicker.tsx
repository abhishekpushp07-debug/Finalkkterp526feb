import { Check, X } from "lucide-react-native";
import { useState } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, TextInput, View } from "react-native";

import { type Choice, useList } from "@/src/Picker";
import { font, radius, space, useTheme } from "@/src/theme";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

type Props = {
  title: string;
  list?: string | null;
  choices?: Choice[];
  extra?: string;
  picked: Choice[];
  onDone: (picked: Choice[]) => void;
  onClose: () => void;
  testID: string;
};

export function Chip({ choice, on, onPress, testID }: { choice: Choice; on: boolean; onPress: () => void; testID: string }) {
  const { colors, scheme } = useTheme();
  return (
    <Press
      testID={testID}
      onPress={onPress}
      style={[
        s.chip,
        on
          ? { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 14px ${colors.bubbleGlow}, 0 3px 10px ${scheme === "dark" ? "rgba(0,0,0,0.35)" : "rgba(15,39,51,0.08)"}` }
          : { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim },
      ]}
    >
      {on ? <Check size={13} color={colors.teal} strokeWidth={3} /> : null}
      <Txt v="label" color={on ? colors.onSurface : colors.onSurfaceTertiary} lines={1}>
        {choice.name}
      </Txt>
    </Press>
  );
}

/** Many names at once: glowing chips, search, Select all / Clear, Show more; picked names stay picked while searching. */
export function MultiPicker({ title, list, choices, extra, picked, onDone, onClose, testID }: Props) {
  const { colors } = useTheme();
  const [search, setSearch] = useState("");
  const [sel, setSel] = useState<Choice[]>(picked);
  const shown = useList(list, choices, search, extra);
  const has = (id: string) => sel.some((c) => c.id === id);
  const flip = (c: Choice) => setSel((all) => (all.some((x) => x.id === c.id) ? all.filter((x) => x.id !== c.id) : [...all, c]));
  const selectAll = () => setSel((all) => [...all, ...shown.items.filter((c) => !all.some((x) => x.id === c.id))]);
  return (
    <Sheet title={title} onClose={onClose} testID={testID} tall>
      <View style={s.body}>
        <TextInput
          testID={`${testID}-search`}
          value={search}
          onChangeText={setSearch}
          placeholder="Search"
          placeholderTextColor={colors.muted}
          autoCorrect={false}
          style={[s.search, { color: colors.onSurface, backgroundColor: colors.surfaceTertiary, borderColor: colors.rim, fontFamily: font("Regular") }]}
        />
        <View style={s.tools}>
          <Press testID={`${testID}-select-all`} onPress={selectAll} style={[s.tool, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
            <Txt v="label">Select all</Txt>
          </Press>
          <Press testID={`${testID}-clear`} onPress={() => setSel([])} style={[s.tool, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
            <Txt v="label">Clear</Txt>
          </Press>
          <Txt v="caption" muted style={s.grow} testID={`${testID}-count`}>
            {sel.length ? `${sel.length} picked` : "All"}
          </Txt>
        </View>
        {sel.length > 0 ? (
          <ScrollView horizontal showsHorizontalScrollIndicator={false} style={s.pickedRow} contentContainerStyle={s.picked} testID={`${testID}-picked`}>
            {sel.map((c) => (
              <Press key={c.id} testID={`${testID}-picked-${c.id}`} onPress={() => flip(c)} style={[s.small, { backgroundColor: colors.brandTertiary, borderColor: colors.bubbleRim }]}>
                <Txt v="caption" lines={1}>
                  {c.name}
                </Txt>
                <X size={12} color={colors.muted} />
              </Press>
            ))}
          </ScrollView>
        ) : null}
        {shown.line ? (
          <Txt v="small" testID={`${testID}-error`}>
            {shown.line}
          </Txt>
        ) : null}
        <ScrollView style={s.grow} contentContainerStyle={s.wrap} keyboardShouldPersistTaps="handled">
          {shown.items.map((c) => (
            <Chip key={c.id} choice={c} on={has(c.id)} onPress={() => flip(c)} testID={`${testID}-item-${c.id}`} />
          ))}
          <View style={s.foot}>
            {shown.busy ? <ActivityIndicator color={colors.teal} /> : null}
            {!shown.busy && shown.next ? (
              <Press testID={`${testID}-show-more`} onPress={shown.more} style={[s.tool, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
                <Txt v="label">Show more</Txt>
              </Press>
            ) : null}
          </View>
        </ScrollView>
        <Press testID={`${testID}-done`} onPress={() => onDone(sel)} style={[s.done, { borderColor: colors.rim }]}>
          <LiquidFill round={25} />
          <Txt v="card" color={colors.ink}>
            Done
          </Txt>
        </Press>
      </View>
    </Sheet>
  );
}

const s = StyleSheet.create({
  body: { flex: 1, paddingHorizontal: space.xl, gap: space.sm },
  search: { height: 46, borderRadius: radius.pill, borderWidth: 1, paddingHorizontal: space.lg, fontSize: 15, outlineWidth: 0 },
  tools: { flexDirection: "row", alignItems: "center", gap: space.sm },
  tool: { height: 36, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", flexShrink: 0 },
  grow: { flex: 1 },
  pickedRow: { flexGrow: 0 },
  picked: { gap: space.xs, alignItems: "center", height: 36 },
  small: { height: 28, flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, flexShrink: 0, maxWidth: 200 },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: space.sm, paddingVertical: space.sm },
  chip: { height: 36, flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, maxWidth: 300 },
  foot: { width: "100%", alignItems: "flex-start", paddingVertical: space.sm },
  done: { height: 50, borderRadius: 25, borderWidth: 1, alignItems: "center", justifyContent: "center", overflow: "hidden" },
});
