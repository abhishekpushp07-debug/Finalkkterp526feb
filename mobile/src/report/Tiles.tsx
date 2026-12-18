import { ChevronRight, Lock } from "@/src/icons";
import { StyleSheet, View } from "react-native";

import { show } from "@/src/format";
import { useDrill } from "@/src/report/drill";
import type { Open, Tile } from "@/src/report/types";
import { font, radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

function TileCard({ tile, tabs, testID, plain }: { tile: Tile; tabs: boolean; testID: string; plain?: boolean }) {
  const { colors, tone } = useTheme();
  const drill = useDrill();
  const info = tile.role === "info";
  const edge = tile.tone ? tone[tile.tone] : colors.borderStrong;
  const ink = info ? colors.muted : tile.tone ? tone[tile.tone] : colors.onSurface;
  const open = !tile.lock && tile.open ? tile.open : null;
  const look = [
        s.tile,
        {
          backgroundColor: tile.on ? colors.bubble : info ? colors.border : colors.surfaceSecondary,
          borderColor: tile.on ? colors.bubbleRim : colors.rim,
          boxShadow: tile.on ? `0 0 16px ${colors.bubbleGlow}` : undefined,
        },
        tile.role === "sum" && { borderWidth: 1.5, borderColor: edge },
      ];
  const inside = (
    <>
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
        <Txt v="caption" muted>
          {tile.sub}
        </Txt>
      ) : null}
    </>
  );
  // Inside a block that opens as a whole, the cards are plain so the block's own tap gets through.
  if (plain)
    return (
      <View testID={testID} style={look}>
        {inside}
      </View>
    );
  return (
    <Press testID={testID} glow={open ? radius.md : undefined} onPress={open ? () => drill(open, tabs) : undefined} style={look}>
      {inside}
    </Press>
  );
}

type TilesProps = { items: Tile[]; title?: string; testID: string; open?: Open | null; role?: Tile["role"]; note?: string };

/** A tiles block; the block itself may carry `open` (e.g. Current Status FD / BG → its level), `role` for every card and a `note`. */
export function Tiles({ items, title, testID, open, role, note }: TilesProps) {
  const { colors } = useTheme();
  const drill = useDrill();
  const tabs = items.some((t) => t.on !== undefined);
  const whole = open ?? null;
  const body = (
    <>
      {title || whole ? (
        <View style={s.head}>
          <Txt v="label" style={s.grow}>
            {title ?? ""}
          </Txt>
          {whole ? <ChevronRight size={16} color={colors.muted} /> : null}
        </View>
      ) : null}
      <View style={s.grid}>
        {items.map((t, i) => (
          <View key={`${t.key ?? t.label}-${i}`} style={items.length % 2 === 1 && i === items.length - 1 ? s.full : s.half}>
            <TileCard tile={role && !t.role ? { ...t, role } : t} tabs={tabs} testID={`${testID}-tile-${i}`} plain={!!whole} />
          </View>
        ))}
      </View>
      {note ? (
        <Txt v="caption" muted testID={`${testID}-note`}>
          {note}
        </Txt>
      ) : null}
    </>
  );
  return (
    <View style={s.wrap} testID={testID}>
      {whole ? (
        <Press testID={`${testID}-open`} glow={radius.md} onPress={() => drill(whole)} style={s.wrap}>
          {body}
        </Press>
      ) : (
        body
      )}
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { gap: space.sm },
  head: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grid: { flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between", rowGap: space.sm },
  half: { width: "48.6%" },
  full: { width: "100%" },
  tile: { minHeight: 84, padding: 14, paddingLeft: 14 + 8, borderRadius: radius.md, borderWidth: 1, gap: 4, overflow: "hidden" },
  // Softer tone stripe: 3 dp, 60 % opacity, inset from the edge.
  stripe: { position: "absolute", left: 7, top: 16, bottom: 16, width: 3, borderRadius: 2, opacity: 0.6 },
  label: { fontFamily: font("Medium") },
  top: { flexDirection: "row", alignItems: "flex-start", gap: space.xs },
  grow: { flex: 1 },
  value: { fontSize: 18, lineHeight: 24, fontFamily: font("Bold"), fontVariant: ["tabular-nums"], letterSpacing: -0.2 },
});
