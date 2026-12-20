import { memo, type ReactNode, useMemo } from "react";
import { type StyleProp, StyleSheet, useWindowDimensions, View, type ViewStyle } from "react-native";
import { GestureDetector, usePanGesture } from "react-native-gesture-handler";
import Animated, { type SharedValue, useAnimatedStyle, useSharedValue } from "react-native-reanimated";
import { scheduleOnRN } from "react-native-worklets";

import { cap } from "@/src/format";
import { PctBar, pctOf } from "@/src/report/Bar";
import { gridCell, isFigure, widthOf } from "@/src/report/grid";
import { useRowTap } from "@/src/report/rowTap";
import { segment } from "@/src/report/segment";
import type { Column, Row, TableBlock } from "@/src/report/types";
import { font, gutter, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/**
 * Phase 67 REQ-1005 "Table view": every website column on one line. The first column stays put; the others slide sideways
 * together on one shared offset per table, so the lines, the column head and the sticky head move as one.
 */
const PAD = space.md;
/** The frozen first column is kept narrow so more columns fit beside it. */
const FROZEN = 120;
let movedAt = 0; // a sideways drag is not a tap
const moved = () => void (movedAt = Date.now());
const justMoved = () => Date.now() - movedAt < 350;

function useSpan(table: TableBlock) {
  const { width } = useWindowDimensions();
  return useMemo(() => {
    const [first, ...rest] = table.columns;
    const all = rest.reduce((n, c) => n + widthOf(c), 0);
    const room = width - 2 * gutter - 2 * PAD - 2 - FROZEN;
    return { first, rest, max: Math.max(0, all - room) };
  }, [table.columns, width]);
}

function Slide({ x, max, children }: { x: SharedValue<number>; max: number; children: ReactNode }) {
  const from = useSharedValue(0);
  const pan = usePanGesture({
    activeOffsetX: [-10, 10],
    failOffsetY: [-12, 12],
    onActivate: () => {
      from.set(x.value);
      scheduleOnRN(moved);
    },
    onUpdate: (e) => x.set(Math.min(max, Math.max(0, from.value - e.translationX))),
    onDeactivate: () => scheduleOnRN(moved),
  });
  return (
    <GestureDetector gesture={pan}>
      <View>{children}</View>
    </GestureDetector>
  );
}

function Moving({ x, children }: { x: SharedValue<number>; children: ReactNode }) {
  const move = useAnimatedStyle(() => ({ transform: [{ translateX: -x.value }] }));
  return (
    <View style={s.clip}>
      <Animated.View style={[s.cells, move]}>{children}</Animated.View>
    </View>
  );
}

function Cell({ c, text, testID, quiet, frozen, raw }: { c: Column; text: string; testID: string; quiet?: boolean; frozen?: boolean; raw?: unknown }) {
  const fig = isFigure(c);
  const pct = raw === undefined ? null : pctOf(c.kind, c.label, raw); // Phase 68: a website percent cell gets its thin bar
  const late = c.key === "age_days" && typeof raw === "number" && raw > 30; // Phase 78 REQ-1224: the website shows > 30 days in red
  const { tone } = useTheme();
  return (
    <View style={[s.cell, { width: frozen ? FROZEN : widthOf(c) }, fig && s.right]}>
      <Txt v={quiet ? "caption" : "small"} muted={quiet} lines={3} testID={testID} style={fig ? s.fig : undefined} color={late ? tone.rose : undefined}>
        {text}
      </Txt>
      {pct !== null ? <PctBar value={pct} testID={`${testID}-bar`} /> : null}
    </View>
  );
}

type RowProps = { table: TableBlock; row: Row; testID: string; x: SharedValue<number>; total?: boolean; alt?: boolean; last: boolean };

export const GridRow = memo(function GridRow({ table, row, testID, x, total, alt, last }: RowProps) {
  const { colors } = useTheme();
  const { first, rest, max } = useSpan(table);
  const tap = useRowTap(table, row, first ? gridCell(row, first) : "");
  return (
    <Slide x={x} max={max}>
      <Press testID={testID} flat glow={2} onPress={() => !justMoved() && tap.press()} onLongPress={tap.facts} style={[s.line, segment(colors, last, total)]}>
        {alt && !total ? <View pointerEvents="none" style={[StyleSheet.absoluteFill, { backgroundColor: colors.zebra }]} /> : null}
        {first ? <Cell c={first} text={gridCell(row, first)} testID={`${testID}-c0`} quiet={total} frozen /> : null}
        <Moving x={x}>
          {rest.map((c, i) => (
            <Cell key={c.key} c={c} text={gridCell(row, c)} testID={`${testID}-c${i + 1}`} quiet={total} raw={row[c.key]} />
          ))}
        </Moving>
      </Press>
    </Slide>
  );
});

/** The column names over the Table view (REQ-1001), on the same sideways offset. */
export function GridHead({ table, x, testID, style }: { table: TableBlock; x: SharedValue<number>; testID: string; style?: StyleProp<ViewStyle> }) {
  const { first, rest, max } = useSpan(table);
  return (
    <Slide x={x} max={max}>
      <View style={[s.line, s.head, style]} testID={testID}>
        {first ? <Cell c={first} text={cap(first.label)} testID={`${testID}-c0`} quiet frozen /> : null}
        <Moving x={x}>
          {rest.map((c, i) => (
            <Cell key={c.key} c={c} text={cap(c.label)} testID={`${testID}-c${i + 1}`} quiet />
          ))}
        </Moving>
      </View>
    </Slide>
  );
}

const s = StyleSheet.create({
  line: { flexDirection: "row", alignItems: "flex-start", paddingHorizontal: PAD, paddingVertical: space.md, minHeight: 48 },
  head: { minHeight: 36, paddingVertical: space.sm },
  clip: { flex: 1, overflow: "hidden" },
  cells: { flexDirection: "row" },
  cell: { paddingHorizontal: 6 },
  right: { alignItems: "flex-end" },
  fig: { textAlign: "right", fontVariant: ["tabular-nums"], fontFamily: font("Medium") },
});
