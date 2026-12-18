import { ChevronRight, Pin } from "@/src/icons";
import { type ComponentRef, useRef } from "react";
import { StyleSheet, View } from "react-native";

import { useOpenOnce } from "@/src/openOnce";
import { shownPins, usePins } from "@/src/pins";
import type { Catalog, Report } from "@/src/pipeline";
import { radius, space, useTheme } from "@/src/theme";
import { morphFrom, tapped } from "@/src/ui/Morph";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** 5.6 §3: "Pinned" at the very top of Home: this person's own pins, in the website's order (at most 8). None → nothing. */
export function Pinned({ catalog }: { catalog: Catalog }) {
  const push = useOpenOnce();
  const { colors } = useTheme();
  const pins = shownPins(usePins(catalog));
  if (pins.length === 0) return null;
  return (
    <View testID="pinned" style={s.section}>
      <View style={s.head}>
        <Pin size={16} color={colors.teal} />
        <Txt v="title" testID="pinned-title">
          Pinned
        </Txt>
      </View>
      <View style={[s.lines, { borderColor: colors.rim, backgroundColor: colors.bubble }]}>
        {pins.map((r, i) => (
          <Line key={r.id} r={r} first={i === 0} onPress={() => push(`/report/${r.id}`)} />
        ))}
      </View>
    </View>
  );
}

/** One pinned line; its name flies into the report's title bar (D-65), like a Naye line. */
function Line({ r, first, onPress }: { r: Report; first: boolean; onPress: () => void }) {
  const { colors } = useTheme();
  const box = useRef<ComponentRef<typeof View>>(null);
  return (
    <Press
      testID={`pinned-line-${r.id}`}
      label={r.name}
      sheen={0}
      onPressIn={() => morphFrom(box, r.name, 16)}
      onPress={() => {
        tapped();
        onPress();
      }}
      style={[s.line, !first && { borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.divider }]}
    >
      <View ref={box} collapsable={false} style={s.grow}>
        <Txt v="card" lines={2}>
          {r.name}
        </Txt>
      </View>
      <ChevronRight size={16} color={colors.muted} />
    </Press>
  );
}

const s = StyleSheet.create({
  section: { gap: space.sm },
  head: { flexDirection: "row", alignItems: "center", gap: space.sm },
  lines: { borderRadius: radius.lg, borderWidth: 1, overflow: "hidden" },
  line: { minHeight: 52, paddingHorizontal: space.lg, paddingVertical: space.sm, flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
});
