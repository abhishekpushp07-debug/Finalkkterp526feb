import { ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { indian } from "@/src/format";
import { useShell } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { BAR_HEIGHT } from "@/src/ui/BottomBar";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Problem } from "@/src/ui/Problem";
import { Txt } from "@/src/ui/Txt";

export default function Checking() {
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const { checking, reload } = useShell();
  return (
    <Frame testID="checking" title="Checking" bottom={BAR_HEIGHT + insets.bottom} onRefresh={reload} busy={checking.kind === "ok" && checking.busy}>
      {checking.kind === "line" || checking.kind === "refused" ? (
        <Problem testID="checking-error" line={checking.line} onAgain={checking.kind === "line" ? reload : undefined} />
      ) : null}
      {checking.kind === "ok" ? (
        <>
          <GlassCard style={s.card}>
            <Txt v="small" muted>
              Checking me baaki
            </Txt>
            <Txt v="number" testID="checking-tab-total">
              {indian(checking.data.total)}
            </Txt>
          </GlassCard>
          <View style={s.bleed}>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.chips}>
              {checking.data.types
                .filter((t) => t.count > 0)
                .map((t) => (
                  <View key={t.key} testID={`checking-type-${t.key}`} style={[s.chip, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
                    <Txt v="label">{t.name}</Txt>
                    <Txt v="label" color={colors.teal}>
                      {indian(t.count)}
                    </Txt>
                  </View>
                ))}
            </ScrollView>
          </View>
        </>
      ) : null}
    </Frame>
  );
}

const s = StyleSheet.create({
  card: { padding: space.lg, gap: 2 },
  bleed: { marginHorizontal: -space.lg },
  chips: { height: 56, alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  chip: { height: 36, flexDirection: "row", gap: space.sm, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, alignItems: "center", flexShrink: 0 },
});
