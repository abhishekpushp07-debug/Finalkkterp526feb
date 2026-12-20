import { useState } from "react";
import { StyleSheet, View } from "react-native";

import { deIso } from "@/src/format";
import { PctBar, pctOf } from "@/src/report/Bar";
import type { Block } from "@/src/report/types";
import { font, space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** Phase 68 REQ-1023 (interpreted): a facts block is a 2-column list, labels left and values on one right edge; more than
 * 6 facts show the first 6 + "sab dekho", which opens the rest in place. */
const FIRST = 6;

export function Facts({ block, testID }: { block: Extract<Block, { type: "facts" }>; testID: string }) {
  const { colors } = useTheme();
  const [all, setAll] = useState(false);
  const items = all ? block.items : block.items.slice(0, FIRST);
  return (
    <GlassCard testID={testID} style={s.card}>
      {block.title ? <Txt v="label" style={s.title}>{block.title}</Txt> : null}
      {items.map(([label, text], i) => (
        <Fact key={`${label}-${i}`} label={label} text={text} testID={`${testID}-item-${i}`} line={i > 0 ? colors.divider : undefined} />
      ))}
      {block.items.length > FIRST && !all ? (
        <Press testID={`${testID}-all`} label="sab dekho" onPress={() => setAll(true)} style={s.all}>
          <Txt v="caption" color={colors.onSurfaceSecondary} style={s.allText}>
            sab dekho
          </Txt>
        </Press>
      ) : null}
    </GlassCard>
  );
}

function Fact({ label, text, testID, line }: { label: string; text: string; testID: string; line?: string }) {
  const [pct, long] = [pctOf("text", label, text), text.length > 28]; // Phase 70: a long sentence sits under its label, left
  return (
    <View testID={testID} style={[s.fact, long && s.stack, line ? { borderTopColor: line, borderTopWidth: StyleSheet.hairlineWidth } : null]}>
      <Txt v="small" muted style={s.label}>
        {label}
      </Txt>
      <View style={long ? s.under : s.right}>
        <Txt v="label" style={long ? s.plain : s.value} testID={`${testID}-value`}>
          {deIso(text)}
        </Txt>
        {pct !== null ? <PctBar value={pct} testID={`${testID}-bar`} /> : null}
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  card: { padding: space.lg, gap: 0 },
  title: { fontFamily: font("SemiBold"), marginBottom: space.xs },
  fact: { flexDirection: "row", gap: space.md, paddingVertical: space.sm, alignItems: "flex-start" },
  label: { flex: 1 },
  right: { flex: 1.2, alignItems: "flex-end" },
  value: { textAlign: "right", fontVariant: ["tabular-nums"] },
  stack: { flexDirection: "column", gap: space.xs },
  under: { alignItems: "flex-start" },
  plain: { fontVariant: ["tabular-nums"] },
  all: { minHeight: 36, justifyContent: "center", alignSelf: "flex-start", marginTop: space.xs },
  allText: { fontFamily: font("SemiBold"), textDecorationLine: "underline" },
});
