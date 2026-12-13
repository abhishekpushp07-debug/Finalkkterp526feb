import { StyleSheet } from "react-native";

import { radius, space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { LiquidFill } from "@/src/ui/Liquid";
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
        <Press testID={`${testID}-try-again`} onPress={onAgain} style={[s.again, { borderColor: colors.rim }]}>
          <LiquidFill round={20} />
          <Txt v="label" color={colors.ink}>
            Try again
          </Txt>
        </Press>
      ) : null}
    </GlassCard>
  );
}

const s = StyleSheet.create({
  card: { padding: space.lg, gap: space.md, alignItems: "flex-start" },
  again: { height: 40, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", overflow: "hidden" },
});
