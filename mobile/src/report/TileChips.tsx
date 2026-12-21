import { ChevronRight } from "@/src/icons";
import { StyleSheet, View } from "react-native";

import { cap, deIso, show } from "@/src/format";
import { tileFacts } from "@/src/report/anatomy";
import { useDrill, useListed } from "@/src/report/drill";
import { openFacts } from "@/src/report/FactsSheet";
import { opensHere } from "@/src/report/route";
import type { Tile, Tone } from "@/src/report/types";
import { glassFace, radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

type ChipProps = { tile: Tile; testID: string; accent?: Tone; tabs: boolean; plain?: boolean };

/** Phase 76 REQ-1181: a count / number tile as a compact chip — "Entries 2,270" — same testIDs, same tap (website open, else facts). */
function CountChip({ tile, testID, accent, tabs, plain }: ChipProps) {
  const [{ colors, tone }, drill, listed] = [useTheme(), useDrill(), useListed()];
  const open = !tile.lock && opensHere(tile.open, listed) ? tile.open : null;
  const facts = () => openFacts(tile.label, tileFacts(tile), drill);
  const look = [s.chip, { ...glassFace(colors, colors.glassLine), ...(accent && { borderColor: tone[accent], borderTopColor: tone[accent] }) }];
  const inside = (
    <>
      {accent ? <View testID={`${testID}-accent-${accent}`} style={[s.dot, { backgroundColor: tone[accent] }]} /> : null}
      <Txt v="small" muted style={s.label} lines={2}>
        {cap(deIso(tile.label))}
      </Txt>
      <Txt v="label" color={accent ? tone[accent] : tile.value === 0 ? colors.muted : colors.onSurface} style={s.value} testID={`${testID}-value`}>
        {show(tile.value, tile.kind)}
      </Txt>
      {tile.sub ? <Txt v="caption" muted lines={1}>{deIso(tile.sub)}</Txt> : null}
      {open && !plain ? <ChevronRight testID={`${testID}-chevron`} size={14} color={tone.teal} /> : null}
    </>
  );
  if (plain) return <View testID={testID} style={look}>{inside}</View>;
  return (
    <Press testID={testID} label={`${cap(tile.label)} ${show(tile.value, tile.kind)}`} glow={radius.pill} onPress={open ? () => drill(open, tabs) : facts} onLongPress={facts} style={look}>
      {inside}
    </Press>
  );
}

type RowProps = { items: Tile[]; at: number[]; accents: (Tone | undefined)[]; testID: string; tabs: boolean; plain?: boolean };

/** The chip row under the money tiles, in the website's order. */
export function CountChips({ items, at, accents, testID, tabs, plain }: RowProps) {
  if (!at.length) return null;
  return (
    <View style={s.row} testID={`${testID}-counts`}>
      {at.map((i) => (
        <CountChip key={`${items[i].key ?? items[i].label}-${i}`} tile={items[i]} testID={`${testID}-tile-${i}`} accent={accents[i]} tabs={tabs} plain={plain} />
      ))}
    </View>
  );
}

const s = StyleSheet.create({
  row: { flexDirection: "row", flexWrap: "wrap", gap: space.sm },
  chip: { minHeight: 44, flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: space.md, paddingVertical: space.sm, borderRadius: radius.pill, borderWidth: 1, maxWidth: "100%" },
  label: { flexShrink: 1 },
  dot: { width: 6, height: 6, borderRadius: 3 },
  value: { fontVariant: ["tabular-nums"] },
});
