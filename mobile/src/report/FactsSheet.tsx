import * as Clipboard from "expo-clipboard";
import { useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";

import { ChevronDown, ChevronRight } from "@/src/icons";
import type { Fact } from "@/src/report/anatomy";
import { radius, space, useTheme } from "@/src/theme";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { toast } from "@/src/ui/Toast";
import { Txt } from "@/src/ui/Txt";

/**
 * Phase 65 (REQ-963, REQ-971): every field of a card or row in a glass sheet, in the website's labels and order, formatted
 * as on the card. It closes on swipe down, Back or a tap outside; it is drawn over the report, which keeps its scroll place.
 * Phase 66: a field with its own website open is a link line with a chevron (REQ-983). Internal ids sit under a closed
 * "Technical" section at the bottom (REQ-984). A long press on a figure copies the website-formatted value (REQ-985).
 */
type Go = (open: unknown) => void;

function Item({ f, i, go }: { f: Fact; i: number; go?: Go }) {
  const { colors, tone } = useTheme();
  const tid = `facts-sheet-item-${i}`;
  const copy = () => void Clipboard.setStringAsync(f.value).then(() => toast("Copy ho gaya"));
  const follow = f.open && go ? () => (hideOverlay(), go(f.open)) : undefined;
  return (
    <Press testID={tid} glow={radius.md} flat onPress={follow} onLongPress={copy} style={[s.item, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]}>
      {f.label ? (
        <Txt v="small" muted style={s.label} testID={`${tid}-label`}>
          {f.label}
        </Txt>
      ) : null}
      <Txt v="label" color={follow ? tone.teal : undefined} style={f.label ? s.value : s.whole} testID={`${tid}-value`}>
        {f.value}
      </Txt>
      {follow ? <ChevronRight testID={`${tid}-chevron`} size={16} color={tone.teal} /> : null}
    </Press>
  );
}

function Technical({ facts, from, go }: { facts: Fact[]; from: number; go?: Go }) {
  const { colors } = useTheme();
  const [open, setOpen] = useState(false);
  if (!facts.length) return null;
  return (
    <View style={s.tech}>
      <Press testID="facts-sheet-technical" glow={radius.md} flat onPress={() => setOpen(!open)} state={{ selected: open }} style={[s.techHead, { borderColor: colors.rim }]}>
        <Txt v="small" muted style={s.label}>
          Technical ({facts.length})
        </Txt>
        {open ? <ChevronDown size={16} color={colors.muted} /> : <ChevronRight size={16} color={colors.muted} />}
      </Press>
      {open ? facts.map((f, k) => <Item key={k} f={f} i={from + k} go={go} />) : null}
    </View>
  );
}

export function FactsSheet({ title, facts, go }: { title: string; facts: Fact[]; go?: Go }) {
  const [plain, tech, last] = [facts.filter((f) => !f.tech && !f.last), facts.filter((f) => f.tech), facts.filter((f) => f.last)];
  return (
    <Sheet title={title} onClose={hideOverlay} testID="facts-sheet">
      <ScrollView contentContainerStyle={s.list} testID="facts-sheet-list">
        {plain.map((f, i) => (
          <Item key={i} f={f} i={i} go={go} />
        ))}
        <Technical facts={tech} from={plain.length} go={go} />
        {last.map((f, i) => (
          <Item key={`last-${i}`} f={f} i={plain.length + tech.length + i} go={go} />
        ))}
      </ScrollView>
    </Sheet>
  );
}

export const openFacts = (title: string, facts: Fact[], go?: Go) => showOverlay(<FactsSheet title={title} facts={facts} go={go} />);

const s = StyleSheet.create({
  list: { gap: space.xs + 2, paddingBottom: space.md },
  item: { minHeight: 48, flexDirection: "row", alignItems: "center", flexWrap: "wrap", gap: space.sm, paddingHorizontal: space.lg, paddingVertical: space.sm, borderRadius: radius.md, borderWidth: 1 },
  label: { flex: 1, minWidth: 120 },
  value: { textAlign: "right", fontVariant: ["tabular-nums"], flexShrink: 1 },
  whole: { flex: 1 },
  tech: { gap: space.xs + 2, marginTop: space.sm },
  techHead: { minHeight: 44, flexDirection: "row", alignItems: "center", paddingHorizontal: space.lg, borderRadius: radius.md, borderWidth: 1, borderStyle: "dashed" },
});
