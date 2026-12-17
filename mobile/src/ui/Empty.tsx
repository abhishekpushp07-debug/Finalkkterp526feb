import { Inbox, type LucideIcon } from "@/src/icons";
import { type StyleProp, StyleSheet, View, type ViewStyle } from "react-native";

import { space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Txt } from "@/src/ui/Txt";

/** A calm empty state: a small line-art icon and the website's / guide's own words, centred. */
export function Empty({ line, fix, icon: Icon = Inbox, testID, style }: { line: string; fix?: string | null; icon?: LucideIcon; testID: string; style?: StyleProp<ViewStyle> }) {
  const { colors } = useTheme();
  return (
    <GlassCard testID={testID} style={[s.card, style]}>
      <View style={[s.icon, { backgroundColor: colors.brandTertiary, borderColor: colors.rim }]}>
        <Icon size={22} color={colors.teal} strokeWidth={1.5} />
      </View>
      <Txt v="label" muted style={s.text} testID={`${testID}-line`}>
        {line}
      </Txt>
      {fix ? (
        <Txt v="small" muted style={s.text} testID={`${testID}-fix`}>
          {fix}
        </Txt>
      ) : null}
    </GlassCard>
  );
}

const s = StyleSheet.create({
  card: { paddingVertical: space.xl, paddingHorizontal: space.lg, alignItems: "center", gap: space.md },
  icon: { width: 48, height: 48, borderRadius: 24, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  text: { textAlign: "center" },
});
