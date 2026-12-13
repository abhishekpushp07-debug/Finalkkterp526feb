import { SlidersHorizontal } from "lucide-react-native";
import { StyleSheet, View } from "react-native";

import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** Glass "Filters" pill; the badge = filters not at their catalog default. */
export function FilterPill({ count, onPress, testID }: { count: number; onPress: () => void; testID: string }) {
  const { colors } = useTheme();
  return (
    <Press
      testID={testID}
      label="Filters"
      slop={6}
      onPress={onPress}
      style={[s.pill, { backgroundColor: colors.bubble, borderColor: count ? colors.bubbleRim : colors.rim, boxShadow: count ? `0 0 14px ${colors.bubbleGlow}` : undefined }]}
    >
      <SlidersHorizontal size={15} color={colors.onSurface} />
      <Txt v="label">Filters</Txt>
      {count > 0 ? (
        <View testID={`${testID}-badge`} style={[s.badge, { backgroundColor: colors.rose }]}>
          <Txt v="caption" color={colors.onBrand}>
            {String(count)}
          </Txt>
        </View>
      ) : null}
    </Press>
  );
}

const s = StyleSheet.create({
  pill: { height: 36, flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, flexShrink: 0 },
  badge: { minWidth: 20, height: 20, borderRadius: 10, alignItems: "center", justifyContent: "center", paddingHorizontal: 5 },
});
