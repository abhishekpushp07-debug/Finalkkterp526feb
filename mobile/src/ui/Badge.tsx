import { StyleSheet, View } from "react-native";

import { radius, space, useTheme } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

/** A small quiet pill beside a heading — Phase 78 REQ-1224 "total me nahi" on the website's supplier-advance table. */
export function Badge({ text, testID }: { text: string; testID: string }) {
  const { colors } = useTheme();
  return (
    <View testID={testID} style={[s.pill, { borderColor: colors.borderStrong, backgroundColor: colors.surfaceTertiary }]}>
      <Txt v="caption" color={colors.onSurfaceSecondary}>
        {text}
      </Txt>
    </View>
  );
}

const s = StyleSheet.create({ pill: { borderWidth: 1, borderRadius: radius.pill, paddingHorizontal: space.sm, paddingVertical: 2 } });
