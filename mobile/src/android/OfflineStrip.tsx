import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useOnline } from "@/src/checking/online";
import { WifiOff } from "@/src/icons";
import { radius, space, useTheme } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

/**
 * Phase 82 REQ-1303: while the phone has no network, one calm strip under the status bar on every signed-in screen; the
 * screen under it stays as it was (nothing is cleared). Screens showing a "Internet nahi hai" Problem ask again on
 * their own when the network is back (Problem.tsx); the strip only goes away.
 */
export function OfflineStrip() {
  const online = useOnline();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  if (online) return null;
  return (
    <View pointerEvents="none" style={[s.wrap, { top: insets.top + 6 }]} testID="offline-strip" accessibilityLiveRegion="polite">
      <View style={[s.pill, { backgroundColor: colors.surface, borderColor: colors.amberRim, boxShadow: `0 6px 16px ${colors.bubbleGlow}` }]}>
        <WifiOff size={15} color={colors.amberInk} />
        <Txt v="small" color={colors.onSurface} testID="offline-strip-line">
          Internet nahi hai
        </Txt>
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { position: "absolute", left: 0, right: 0, alignItems: "center", zIndex: 40 },
  pill: { flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: space.lg, height: 34, borderRadius: radius.pill, borderWidth: 1 },
});
