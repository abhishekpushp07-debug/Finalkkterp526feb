import { Lock } from "lucide-react-native";
import { StyleSheet, View } from "react-native";

import { show } from "@/src/format";
import { useDrill } from "@/src/report/drill";
import type { Tile } from "@/src/report/types";
import { font, radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

function TileCard({ tile, tabs, testID }: { tile: Tile; tabs: boolean; testID: string }) {
  const { colors, tone } = useTheme();
  const drill = useDrill();
  const info = tile.role === "info";
  const edge = tile.tone ? tone[tile.tone] : colors.borderStrong;
  const ink = info ? colors.muted : tile.tone ? tone[tile.tone] : colors.onSurface;
  const open = !tile.lock && tile.open ? tile.open : null;
  return (
    <Press
      testID={testID}
      glow={open ? radius.md : undefined}
      onPress={open ? () => drill(open, tabs) : undefined}
      style={[
        s.tile,
        {
          backgroundColor: tile.on ? colors.bubble : info ? colors.border : colors.surfaceSecondary,
          borderColor: tile.on ? colors.bubbleRim : colors.rim,
          boxShadow: tile.on ? `0 0 16px ${colors.bubbleGlow}` : undefined,
        },
        tile.role === "sum" && { borderWidth: 1.5, borderColor: edge },
      ]}
    >
      <View style={[s.stripe, { backgroundColor: info ? colors.borderStrong : edge }]} />
      <View style={s.top}>
        <Txt v="small" muted style={[s.grow, s.label]} lines={3}>
          {tile.label}
        </Txt>
        {tile.lock ? <Lock testID={`${testID}-lock`} size={13} color={colors.muted} /> : null}
      </View>
      <Txt v="card" color={ink} style={s.value} fit testID={`${testID}-value`}>
        {show(tile.value, tile.kind)}
      </Txt>
      {tile.sub ? (
        <Txt v="caption" muted lines={3}>
          {tile.sub}
        </Txt>
      ) : null}
    </Press>
  );
}

export function Tiles({ items, title, testID }: { items: Tile[]; title?: string; testID: string }) {
  const tabs = items.some((t) => t.on !== undefined);
  return (
    <View style={s.wrap} testID={testID}>
      {title ? <Txt v="label">{title}</Txt> : null}
      <View style={s.grid}>
        {items.map((t, i) => (
          <View key={`${t.key ?? t.label}-${i}`} style={items.length % 2 === 1 && i === items.length - 1 ? s.full : s.half}>
            <TileCard tile={t} tabs={tabs} testID={`${testID}-tile-${i}`} />
          </View>
        ))}
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { gap: space.sm },
  grid: { flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between", rowGap: space.sm },
  half: { width: "48.6%" },
  full: { width: "100%" },
  tile: { minHeight: 84, padding: space.md, paddingLeft: space.md + 8, borderRadius: radius.md, borderWidth: 1, gap: 4, overflow: "hidden" },
  // Softer tone stripe: 3 dp, 60 % opacity, inset from the edge.
  stripe: { position: "absolute", left: 7, top: 16, bottom: 16, width: 3, borderRadius: 2, opacity: 0.6 },
  label: { fontFamily: font("Medium") },
  top: { flexDirection: "row", alignItems: "flex-start", gap: space.xs },
  grow: { flex: 1 },
  value: { fontSize: 17, lineHeight: 23, fontFamily: font("Bold"), fontVariant: ["tabular-nums"] },
});
