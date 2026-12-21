import { memo, type ReactNode } from "react";
import { Pressable, StyleSheet, View } from "react-native";

import { GroupHead } from "@/src/home/GroupHead";
import { Stagger } from "@/src/motion";
import { glassFace, radius, space, useTheme } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

type Line = { kind: "line"; key: string; name: string; group: { key: string; name: string }; needs: string[] };
type Head = { kind: "head"; key: string; group: { key: string; name: string }; at: number; ids: (string | null)[] };
type Props = { item: Line | Head; index: number; first: boolean; onOpen: (key: string) => void };

/**
 * F-79b Q-1241: one All Reports list item, memoised on its item (a recycled cell re-draws only when its line changes).
 * A line is a plain Pressable with a static press look (no animated styles per row) and no repeated group tag (its head card names
 * the group); only the first 8 rise in on first paint.
 */
export const ReportItem = memo(function ReportItem({ item, index, first, onOpen }: Props) {
  const body = item.kind === "head" ? <GroupHead gkey={item.group.key} name={item.group.name} at={item.at} ids={item.ids} testID={`all-reports-${item.group.key}`} /> : <ReportLine line={item} onOpen={onOpen} />;
  return first && index < 8 ? <Stagger i={index} on={first}>{body}</Stagger> : body;
}, (a, b) => a.item === b.item && a.first === b.first && a.index === b.index);

function ReportLine({ line, onOpen }: { line: Line; onOpen: (key: string) => void }) {
  const { colors } = useTheme();
  return (
    <Pressable testID={`all-reports-line-${line.key}`} accessibilityRole="button" onPress={() => onOpen(line.key)} style={({ pressed }) => [s.line, { ...glassFace(colors, colors.glassLine), ...(pressed && { borderColor: colors.roseRim, borderTopColor: colors.roseRim }), opacity: pressed ? 0.85 : 1 }]}>
      <View style={s.grow}>
        <Txt v="label" lines={2}>
          {line.name}
        </Txt>
        {line.needs.length ? (
          <Tag bg={colors.roseGlass} rim={colors.roseRim}>
            <Txt v="caption" color={colors.roseInk} lines={1} testID={`all-reports-needs-${line.key}`}>
              {`needs ${line.needs.join(", ")}`}
            </Txt>
          </Tag>
        ) : null}
      </View>
      <View style={[s.chev, { borderColor: colors.muted }]} />
    </Pressable>
  );
}

const Tag = ({ bg, rim, children }: { bg: string; rim: string; children: ReactNode }) => <View style={[s.tag, { backgroundColor: bg, borderColor: rim }]}>{children}</View>;

const s = StyleSheet.create({
  line: { minHeight: 56, paddingHorizontal: space.lg, paddingVertical: space.sm, flexDirection: "row", alignItems: "center", gap: space.sm, borderRadius: 14, borderWidth: 1 },
  grow: { flex: 1, gap: 4 },
  chev: { width: 8, height: 8, borderTopWidth: 1.6, borderRightWidth: 1.6, transform: [{ rotate: "45deg" }], marginRight: 4 }, // one view, not an SVG (F-79c)
  tag: { alignSelf: "flex-start", height: 22, paddingHorizontal: space.sm, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", maxWidth: 220 },
});
