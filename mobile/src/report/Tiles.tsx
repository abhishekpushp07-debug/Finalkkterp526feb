import { ChevronRight, Lock } from "@/src/icons";
import { StyleSheet, View } from "react-native";

import { cap, deIso, show } from "@/src/format";
import { tileFacts } from "@/src/report/anatomy";
import { Clamp } from "@/src/report/Bar"; import { TileBar } from "@/src/report/TileBar";
import { useDrill, useListed } from "@/src/report/drill";
import { openFacts } from "@/src/report/FactsSheet";
import { opensHere } from "@/src/report/route";
import { CountChips } from "@/src/report/TileChips";
import { useRowSizes } from "@/src/report/tileFit";
import { isZero, meanings, tileLayout } from "@/src/report/tileLook";
import type { Open, Tile, Tone } from "@/src/report/types";
import { font, glassFace, radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

type CardProps = { tile: Tile; tabs: boolean; testID: string; plain?: boolean; size?: number; accent?: Tone; hero?: boolean };

/** Phase 65 anatomy (REQ-960, 966, 967, 970): label · figure (never cut) · one secondary line; a chevron only with a website open.
 * Phase 76: the page's hero is wider and larger; the edge and figure colour only by meaning (REQ-1182/1183); a zero is muted (REQ-1184). */
function TileCard({ tile, tabs, testID, plain, size, accent, hero }: CardProps) {
  const [{ colors, tone }, drill] = [useTheme(), useDrill()];
  const info = tile.role === "info";
  const edge = accent ? tone[accent] : colors.borderStrong;
  const neg = typeof tile.value === "number" && tile.value < 0; // REQ-1183: only a negative figure takes the negative tone; a website tone stays on the edge
  const ink = info || isZero(tile) ? colors.muted : neg ? tone.rose : colors.onSurface;
  const listed = useListed();
  const open = !tile.lock && opensHere(tile.open, listed) ? tile.open : null;
  const facts = () => openFacts(tile.label, tileFacts(tile), drill);
  const look = [
    s.tile,
    { ...glassFace(colors, hero ? colors.glassHero : colors.glassLine), ...(tile.on && { backgroundColor: colors.bubble, borderColor: colors.bubbleRim }), ...(info && { backgroundColor: colors.border }) },
    hero && s.hero,
    tile.on && { boxShadow: `0 0 16px ${colors.bubbleGlow}` },
    tile.role === "sum" && { borderWidth: 1.5, borderColor: edge, borderTopColor: edge },
    hero && neg && { backgroundColor: colors.roseGlass, borderColor: colors.roseRim, borderTopColor: colors.rim }, // a negative hero reads as one at a glance
  ];
  const inside = (
    <>
      {accent ? <View testID={`${testID}-accent-${accent}`} style={[s.stripe, { backgroundColor: edge }]} /> : null}
      <View style={s.top}>
        <Txt v={hero ? "label" : "small"} muted style={[s.grow, s.label]} lines={3}>
          {cap(deIso(tile.label))}
        </Txt>
        {tile.lock ? <Lock testID={`${testID}-lock`} size={13} color={colors.muted} /> : null}
        {open && !plain ? <ChevronRight testID={`${testID}-chevron`} size={16} color={tone.teal} /> : null}
      </View>
      {tile.value !== null && tile.value !== undefined && tile.value !== "" ? (
        <Txt v="card" color={ink} style={[s.value, hero ? s.big : size ? { fontSize: size, lineHeight: Math.round(size * 1.27) } : size === 0 ? s.prose : null]} fit={size !== 0} testID={`${testID}-value`}>
          {show(tile.value, tile.kind)}
        </Txt>
      ) : null}
      <TileBar tile={tile} testID={`${testID}-bar`} color={accent ? tone[accent] : undefined} />
      {tile.sub ? (
        <Txt v="caption" muted lines={plain ? undefined : 1}>
          {deIso(tile.sub)}
        </Txt>
      ) : null}
    </>
  );
  // Inside a block that opens as a whole, the cards are plain so the block's own tap gets through.
  if (plain) return <View testID={testID} style={look}>{inside}</View>;
  return (
    <Press testID={testID} glow={radius.md} onPress={open ? () => drill(open, tabs) : facts} onLongPress={facts} style={look}>
      {inside}
    </Press>
  );
}

type TilesProps = { items: Tile[]; title?: string; testID: string; open?: Open | null; role?: Tile["role"]; note?: string; hero?: boolean };

/** A tiles block; the block itself may carry `open` (e.g. Current Status FD / BG → its level), `role` for every card and a `note`. */
export function Tiles({ items, title, testID, open, role, note, hero: lead }: TilesProps) {
  const { colors } = useTheme();
  const drill = useDrill();
  const [tabs, whole] = [items.some((t) => t.on !== undefined), open ?? null];
  const [{ hero, grid, chips }, accents] = [tileLayout(items, !!lead), meanings(items)];
  const { sizes, wide, onLayout } = useRowSizes(grid.map((i) => items[i])); // Phase 70: one figure size per tile row
  const card = (i: number, big?: boolean, size?: number) => (
    <TileCard tile={role && !items[i].role ? { ...items[i], role } : items[i]} tabs={tabs} testID={`${testID}-tile-${i}`} plain={!!whole} size={size} accent={accents[i]} hero={big} />
  );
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
      {hero >= 0 ? card(hero, true) : null}
      <View style={s.grid} onLayout={onLayout}>
        {grid.map((i, k) => (
          <View key={`${items[i].key ?? items[i].label}-${i}`} style={wide.has(k) ? s.full : s.half}>
            {card(i, false, sizes[k])}
          </View>
        ))}
      </View>
      <CountChips items={items} at={chips} accents={accents} testID={testID} tabs={tabs} plain={!!whole} />
      {note ? <Clamp v="caption" text={note} testID={`${testID}-note`} /> : null}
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
  wrap: { gap: space.md },
  head: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grid: { flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between", rowGap: space.md },
  half: { width: "48.6%" },
  full: { width: "100%" },
  tile: { flexGrow: 1, justifyContent: "space-between", paddingVertical: space.md, paddingHorizontal: space.lg, borderRadius: radius.md, borderWidth: 1, gap: space.xs, overflow: "hidden" }, // Phase 76 REQ-1188: height = content; figures level in a row
  hero: { paddingVertical: space.xl, gap: space.sm, borderRadius: radius.lg },
  big: { fontSize: 38, lineHeight: 46, letterSpacing: -0.8 },
  stripe: { position: "absolute", left: 0, top: space.lg, bottom: space.lg, width: 3, borderTopRightRadius: 2, borderBottomRightRadius: 2 },
  label: { fontFamily: font("Medium") }, grow: { flex: 1 },
  top: { flexDirection: "row", alignItems: "flex-start", gap: space.xs },
  prose: { fontSize: 15, lineHeight: 20, fontFamily: font("SemiBold"), letterSpacing: 0 }, // Phase 71: a sentence value wraps, never shrinks
  value: { fontSize: 22, lineHeight: 28, fontFamily: font("Bold"), fontVariant: ["tabular-nums"], letterSpacing: -0.2 },
});
