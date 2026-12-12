import { StyleSheet } from "react-native";

import { radius, space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

export function Problem({ line, onAgain, testID }: { line: string; onAgain?: () => void; testID: string }) {
  const { colors } = useTheme();
  return (
    <GlassCard testID={testID} style={s.card}>
      <Txt v="label" testID={`${testID}-line`}>
        {line}
      </Txt>
      {onAgain ? (
        <Press testID={`${testID}-try-again`} onPress={onAgain} style={[s.again, { backgroundColor: colors.brandPrimary }]}>
          <Txt v="label" color={colors.onBrandPrimary}>
            Try again
          </Txt>
        </Press>
      ) : null}
    </GlassCard>
  );
}

const s = StyleSheet.create({
  card: { padding: space.lg, gap: space.md, alignItems: "flex-start" },
  again: { height: 40, paddingHorizontal: space.xl, borderRadius: radius.pill, justifyContent: "center" },
});
