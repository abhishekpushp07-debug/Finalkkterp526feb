import { useRouter } from "expo-router";
import { ChevronRight, LayoutList, type LucideIcon } from "lucide-react-native";
import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet, View } from "react-native";

import { GRID, reportIndex } from "@/src/content";
import type { Catalog } from "@/src/pipeline";
import { space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

function Badge({ icon: Icon, sky }: { icon: LucideIcon; sky?: boolean }) {
  const { colors } = useTheme();
  return (
    <View style={[s.badge, { borderColor: colors.rim, boxShadow: `0 4px 12px ${colors.bubbleGlow}` }]}>
      <LinearGradient colors={sky ? [colors.meshSky, colors.surfaceTertiary] : [colors.meshTeal, colors.surfaceTertiary]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={[StyleSheet.absoluteFill, s.badgeRound]} />
      <View style={[s.shine, { backgroundColor: colors.rimSoft }]} />
      <View>
        <Icon size={22} color={sky ? colors.sky : colors.teal} strokeWidth={2} />
      </View>
    </View>
  );
}

export function Grid({ catalog }: { catalog: Catalog }) {
  const router = useRouter();
  const { colors } = useTheme();
  const index = reportIndex(catalog);
  const tiles = GRID.filter((t) => index.has(t.id));
  return (
    <View style={s.wrap}>
      <View style={s.grid}>
        {tiles.map((t, i) => (
          <Press key={t.id} testID={`grid-${t.id}`} onPress={() => router.push(`/report/${t.id}`)} style={tiles.length % 2 === 1 && i === tiles.length - 1 ? s.full : s.cell}>
            <GlassCard style={[s.tile, { backgroundColor: i % 3 === 1 ? colors.tileSky : colors.tileTeal }]}>
              <Badge icon={t.icon} sky={i % 3 === 1} />
              <Txt v="card" lines={2}>
                {t.name}
              </Txt>
            </GlassCard>
          </Press>
        ))}
      </View>
      <Press testID="grid-all-reports" onPress={() => router.push("/all-reports")}>
        <GlassCard style={s.all}>
          <Badge icon={LayoutList} />
          <Txt v="card" style={s.grow}>
            All reports
          </Txt>
          <ChevronRight size={20} color={colors.muted} />
        </GlassCard>
      </Press>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { gap: space.md },
  grid: { flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between", rowGap: space.md },
  cell: { width: "48.2%" },
  full: { width: "100%" },
  tile: { padding: space.md + 2, gap: space.sm, height: 100, justifyContent: "space-between" },
  all: { padding: space.lg, flexDirection: "row", alignItems: "center", gap: space.md },
  badge: { width: 44, height: 44, borderRadius: 22, borderWidth: 1, alignItems: "center", justifyContent: "center", overflow: "hidden" },
  badgeRound: { borderRadius: 22 },
  shine: { position: "absolute", top: 3, left: 8, right: 8, height: 14, borderRadius: 7 },
  grow: { flex: 1 },
});
