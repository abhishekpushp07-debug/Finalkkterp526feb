import { type LucideIcon } from "@/src/icons";
import { type StyleProp, StyleSheet, View, type ViewStyle } from "react-native";

import { space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Illustration } from "@/src/ui/Illustration";
import { Txt } from "@/src/ui/Txt";

/**
 * A calm empty state (D-61): the brand's line-art illustration, the website's / guide's own words as Title + Body, centred.
 * A screen-specific icon (search: SearchX) stays as a small badge on the illustration.
 */
export function Empty({ line, fix, icon: Icon, testID, style }: { line: string; fix?: string | null; icon?: LucideIcon; testID: string; style?: StyleProp<ViewStyle> }) {
  const { colors } = useTheme();
  return (
    <GlassCard testID={testID} style={[s.card, style]}>
      <View>
        <Illustration kind="empty" />
        {Icon ? (
          <View style={[s.badge, { backgroundColor: colors.surface, borderColor: colors.rim }]}>
            <Icon size={14} color={colors.teal} />
          </View>
        ) : null}
      </View>
      <Txt v="title" style={s.text} testID={`${testID}-line`}>
        {line}
      </Txt>
      {fix ? (
        <Txt v="body" muted style={s.text} testID={`${testID}-fix`}>
          {fix}
        </Txt>
      ) : null}
    </GlassCard>
  );
}

const s = StyleSheet.create({
  card: { paddingVertical: space.xl, paddingHorizontal: space.lg, alignItems: "center", gap: space.sm },
  badge: { position: "absolute", right: -4, bottom: -2, width: 26, height: 26, borderRadius: 13, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  text: { textAlign: "center" },
});
