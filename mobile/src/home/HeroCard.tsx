import { ChevronRight } from "@/src/icons";
import { useDeferredValue } from "react";
import { StyleSheet, View } from "react-native";

import { reportIndex } from "@/src/content";
import { cap, deIso, show } from "@/src/format";
import { useOpenOnce } from "@/src/openOnce";
import type { Catalog } from "@/src/pipeline";
import { asOfText } from "@/src/report/AsOf";
import { answerTime } from "@/src/report/shape";
import { tileLayout } from "@/src/report/tileLook";
import type { ReportAnswer, Tile } from "@/src/report/types";
import { useLoad } from "@/src/shell";
import { glassFace, radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

const HERO = "current-status";

/** Phase 87 REQ-1400 / 1402: the Company Report's own hero tile (website hint, else its first money tile) as Home's hero. */
export function HeroCard({ catalog }: { catalog: Catalog }) {
  const later = useDeferredValue(true, false); // asked just after Home's first content paint (REQ-1406: first paint no slower)
  return reportIndex(catalog).has(HERO) ? later ? <Hero /> : <View style={s.bone} /> : null;
}

function Hero() {
  const push = useOpenOnce();
  const [got] = useLoad<ReportAnswer>(`/reports/${HERO}`);
  const { colors } = useTheme(); // a still placeholder in the card's shape: no shimmer racing Home's first paint at 4× CPU
  if (got.kind === "loading") return <View testID="home-hero-loading" style={[s.bone, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]} />;
  if (got.kind !== "ok") return null; // the report itself says why; Home stays calm
  const tiles = (got.data.blocks ?? []).find((b) => b.type === "tiles") as { items: Tile[] } | undefined;
  const at = tiles ? tileLayout(tiles.items, true).hero : -1;
  if (!tiles || at < 0) return null;
  return <HeroFace tile={tiles.items[at]} name={got.data.title} time={answerTime(got.data)} onOpen={() => push(`/report/${HERO}`)} />;
}

function HeroFace({ tile, name, time, onOpen }: { tile: Tile; name?: string; time: string | null; onOpen: () => void }) {
  const { colors } = useTheme();
  const neg = typeof tile.value === "number" && tile.value < 0;
  return (
    <Press testID="home-hero" glow={radius.lg} onPress={onOpen} style={[s.card, glassFace(colors, colors.glassHero)]}>
      <View style={s.top}>
        <Txt v="small" muted lines={1} style={s.grow} testID="home-hero-label">
          {cap(deIso(tile.label))}
        </Txt>
        <ChevronRight size={18} color={colors.muted} />
      </View>
      <Txt v="number" color={neg ? colors.roseInk : colors.onSurface} fit testID="home-hero-value" style={s.value}>
        {show(tile.value, tile.kind)}
      </Txt>
      <Txt v="caption" muted lines={1} testID="home-hero-from">
        {[name !== tile.label ? name : null, time ? `Abhi ka · ${asOfText(time)}` : null].filter(Boolean).join("  ·  ")}
      </Txt>
    </Press>
  );
}

const s = StyleSheet.create({
  card: { borderRadius: radius.lg, borderWidth: 1, padding: space.lg, gap: space.xs, minHeight: 132, justifyContent: "center", overflow: "hidden" },
  top: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  value: { fontSize: 34, lineHeight: 42 },
  bone: { height: 132, borderRadius: radius.lg, borderWidth: 1 },
});
