import { StyleSheet, View } from "react-native";
import Animated, { type SharedValue, useAnimatedStyle } from "react-native-reanimated";

import { groupOf, linesOf, wide } from "@/src/report/grid";
import { type Pin, usePinned } from "@/src/report/pin";
import { Columns, TableViewPill } from "@/src/report/TableParts";
import { font, gutter, space, useTheme } from "@/src/theme";
import { headShrink, SHRINK } from "@/src/ui/headShrink";
import { Txt } from "@/src/ui/Txt";

type Props = { pin: Pin; top: number; grid: Set<string>; xOf: (tb: string) => SharedValue<number>; onGrid: (tb: string) => void };

/** D-59 + Phase 67 REQ-1001/1002/1008: the table on top keeps its name, "N of M lines", Table view, the pinned date and column names. */
export function Sticky({ pin, top, grid, xOf, onGrid }: Props) {
  const { colors } = useTheme();
  const p = usePinned(pin);
  const lift = useAnimatedStyle(() => ({ transform: [{ translateY: -SHRINK * headShrink.value }] })); // follows the compact header
  if (!p) return null;
  const { table, tb } = p;
  const lines = linesOf(table);
  const group = groupOf(table, p.row);
  return (
    <Animated.View pointerEvents="box-none" testID="report-sticky-head" style={[s.stuck, { top, backgroundColor: colors.frost, borderBottomColor: colors.borderStrong, backdropFilter: "blur(14px)" } as object, lift]}>
      <View style={s.row} pointerEvents="box-none">
        <Txt v="caption" lines={1} style={[s.grow, s.name]}>
          {table.title}
        </Txt>
        {lines ? (
          <Txt v="caption" muted testID="report-sticky-lines">
            {lines}
          </Txt>
        ) : null}
        {wide(table) ? <TableViewPill testID="report-sticky-table-view" on={grid.has(tb)} onPress={() => onGrid(tb)} up /> : null}
      </View>
      {group ? (
        <Txt v="caption" muted testID="report-sticky-group" style={s.group}>
          {group}
        </Txt>
      ) : null}
      <View style={s.bleed}>
        <Columns table={table} grid={grid.has(tb)} x={xOf(tb)} testID="report-sticky-columns" sticky />
      </View>
    </Animated.View>
  );
}

const s = StyleSheet.create({
  stuck: { position: "absolute", left: 0, right: 0, paddingTop: space.xs, paddingHorizontal: gutter, borderBottomWidth: StyleSheet.hairlineWidth },
  row: { minHeight: 36, flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  name: { fontFamily: font("SemiBold") },
  group: { marginTop: -space.xs },
  bleed: { marginHorizontal: 1 },
});
