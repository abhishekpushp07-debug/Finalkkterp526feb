import { ChevronRight } from "@/src/icons";
import { memo } from "react";
import { StyleSheet, View } from "react-native";

import { rowCard } from "@/src/report/anatomy";
import { RowBar } from "@/src/report/Bar";
import { slotted } from "@/src/report/grid";
import { useRowTap } from "@/src/report/rowTap";
import { segment } from "@/src/report/segment";
import type { Row, TableBlock } from "@/src/report/types";
import { font, glassFace, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

export { isDated } from "@/src/report/grid";

type Props = { table: TableBlock; row: Row; testID: string; total?: boolean; alt?: boolean; seg?: "mid" | "last" };

export const RowCard = memo(function RowCard({ table, row, testID, total, alt, seg }: Props) {
  const { colors, tone } = useTheme();
  // Phase 65 anatomy (title + hero, one secondary line, every field in the facts sheet); Phase 66: a drill only when the open leads here
  const card = rowCard(row, table.columns);
  const tap = useRowTap(table, row, card.title);
  // Phase 67 REQ-1004: in a report a line is a part of its table's panel (hairline, no box); alone (entry lines) it stays a card
  const look = seg ? segment(colors, seg === "last", total) : [s.box, glassFace(colors, colors.glassLine), total && { borderColor: colors.borderStrong, borderTopColor: colors.borderStrong }];
  return (
    <Press testID={testID} glow={seg ? 2 : 16} flat onPress={tap.press} onLongPress={tap.facts} style={[s.row, look]}>
      {alt && !total ? <View pointerEvents="none" style={[StyleSheet.absoluteFill, !seg && s.round, { backgroundColor: colors.zebra }]} /> : null}
      <View style={s.headRow}>
        {/* REQ-1003: the website total in a quieter style: muted caption title, softer figure (same metrics), under the stronger hairline */}
        <Txt v={total ? "caption" : "label"} muted={total} style={[s.grow, s.bold]} lines={1} testID={`${testID}-title`}>
          {card.title}
        </Txt>
        {card.hero !== null ? (
          <Txt v="label" color={total ? colors.onSurfaceSecondary : undefined} style={[s.hero, s.money]} testID={`${testID}-amount`}>
            {card.hero}
          </Txt>
        ) : null}
        {/* REQ-1000: the chevron's room is kept on every line of a table with opens, so the figures share one right edge */}
        {tap.open ? <ChevronRight testID={`${testID}-chevron`} size={16} color={tone.teal} /> : slotted(table) ? <View style={s.slot} /> : null}
      </View>
      <RowBar row={row} columns={table.columns} testID={`${testID}-bar`} />
      {card.second ? (
        <Txt v="caption" muted lines={1} testID={`${testID}-below`}>
          {card.second}
        </Txt>
      ) : null}
    </Press>
  );
});

const s = StyleSheet.create({
  headRow: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  bold: { fontFamily: font("SemiBold") },
  row: { minHeight: 68, justifyContent: "center", paddingHorizontal: space.lg, paddingVertical: space.lg, gap: 4 }, // Phase 68: calmer lines
  box: { minHeight: 64, borderRadius: 16, borderWidth: 1, paddingVertical: space.lg, gap: 6 },
  round: { borderRadius: 16 },
  money: { textAlign: "right", fontVariant: ["tabular-nums"] },
  hero: { fontSize: 15, fontFamily: font("Bold"), flexShrink: 0 },
  slot: { width: 16 },
});
