import { Pin } from "@/src/icons";
import { type ComponentRef, createElement, useRef } from "react";
import { ScrollView, StyleSheet, View } from "react-native";

import { iconOf } from "@/src/home/groupLook";
import { NoPins } from "@/src/delight/NoPins";
import { Landing } from "@/src/delight/Pop";
import { useOpenOnce } from "@/src/openOnce";
import { shownPins, usePins } from "@/src/pins";
import type { Catalog, Report } from "@/src/pipeline";
import { gutter, space, useTheme } from "@/src/theme";
import { Droplet } from "@/src/ui/glass/Droplet";
import { morphFrom, tapped } from "@/src/ui/Morph";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

const SIZE = 60;

/** 5.6 §3 + Phase 79 REQ-1244 (ref 4): "Pinned" at the very top of Home — a row of clear glass bubbles (icon + short name), the website's order, at most 8, sideways scroll. None → Phase 81 REQ-1285 glass empty state (a website without pins: nothing). */
export function Pinned({ catalog }: { catalog: Catalog }) {
  const push = useOpenOnce();
  const { colors } = useTheme();
  const told = usePins(catalog);
  const pins = shownPins(told);
  if (pins.length === 0) return told ? <NoPins /> : null;
  return (
    <View testID="pinned" style={s.section}>
      <View style={s.head}>
        <Pin size={16} color={colors.teal} />
        <Txt v="title" testID="pinned-title">Pinned</Txt>
      </View>
      <ScrollView testID="pinned-row" horizontal showsHorizontalScrollIndicator={false} style={s.bleed} contentContainerStyle={s.row}>
        {pins.map((r) => (
          <Landing key={r.id} id={r.id}><Bubble r={r} onPress={() => push(`/report/${r.id}`)} /></Landing>
        ))}
      </ScrollView>
    </View>
  );
}

/** One clear glass bubble; its name flies into the report's title bar (D-65). */
function Bubble({ r, onPress }: { r: Report; onPress: () => void }) {
  const { colors, scheme } = useTheme();
  const box = useRef<ComponentRef<typeof View>>(null);
  return (
    <Press testID={`pinned-line-${r.id}`} label={r.name} sheen={0} onPressIn={() => morphFrom(box, r.name, 16)} onPress={() => (tapped(), onPress())} style={s.item}>
      <View style={[s.ball, { backgroundColor: scheme === "dark" ? "rgba(255,255,255,0.05)" : "rgba(255,255,255,0.42)", boxShadow: scheme === "dark" ? "0 8px 18px rgba(0,0,0,0.5), 0 0 14px rgba(150,200,255,0.16)" : "0 6px 14px rgba(15,39,51,0.14)" }]}>
        <Droplet width={SIZE} height={SIZE} />
        {createElement(iconOf(r.id), { size: 24, color: colors.onSurface })}
      </View>
      <View ref={box} collapsable={false}>
        <Txt v="caption" lines={2} style={s.name}>{r.name}</Txt>
      </View>
    </Press>
  );
}

const s = StyleSheet.create({
  section: { gap: space.sm },
  head: { flexDirection: "row", alignItems: "center", gap: space.sm },
  bleed: { marginHorizontal: -gutter, flexGrow: 0 },
  row: { paddingHorizontal: gutter, paddingVertical: space.xs, gap: space.md },
  item: { width: 76, alignItems: "center", gap: space.xs },
  ball: { width: SIZE, height: SIZE, borderRadius: SIZE / 2, alignItems: "center", justifyContent: "center" },
  name: { textAlign: "center" },
});
