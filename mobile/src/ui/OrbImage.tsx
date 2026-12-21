import type { LucideIcon } from "@/src/icons";
import { memo } from "react";
import { Image, StyleSheet, View } from "react-native";

import { type Tone, useTheme } from "@/src/theme";

/** F-79b Q-1241: the static liquid orb pre-rendered once per tone and theme (scripts/p79/orbs79.mjs, level 0.68) for long lists. */
const ORBS: Record<"light" | "dark", Record<Tone, number>> = {
  light: {
    navy: require("@/assets/orbs/orb_light_navy.webp"), teal: require("@/assets/orbs/orb_light_teal.webp"), blue: require("@/assets/orbs/orb_light_blue.webp"), green: require("@/assets/orbs/orb_light_green.webp"),
    purple: require("@/assets/orbs/orb_light_purple.webp"), rose: require("@/assets/orbs/orb_light_rose.webp"), gold: require("@/assets/orbs/orb_light_gold.webp"), slate: require("@/assets/orbs/orb_light_slate.webp"),
  },
  dark: {
    navy: require("@/assets/orbs/orb_dark_navy.webp"), teal: require("@/assets/orbs/orb_dark_teal.webp"), blue: require("@/assets/orbs/orb_dark_blue.webp"), green: require("@/assets/orbs/orb_dark_green.webp"),
    purple: require("@/assets/orbs/orb_dark_purple.webp"), rose: require("@/assets/orbs/orb_dark_rose.webp"), gold: require("@/assets/orbs/orb_dark_gold.webp"), slate: require("@/assets/orbs/orb_dark_slate.webp"),
  },
};

/** One image + the existing icon on it (white, in the liquid); no shadow of its own — its card carries the one shadow (Phase 80 REQ-1262). */
export const OrbImage = memo(function OrbImage({ tone, icon: Icon, size: S = 44, testID }: { tone: Tone; icon: LucideIcon; size?: number; testID?: string }) {
  const { scheme } = useTheme();
  return (
    <View testID={testID} style={{ width: S, height: S, borderRadius: S / 2 }} importantForAccessibility="no-hide-descendants" accessibilityElementsHidden>
      <Image source={ORBS[scheme === "dark" ? "dark" : "light"][tone]} style={[StyleSheet.absoluteFill, { width: S, height: S }]} />
      <View style={[s.icon, { top: S * 0.18 }]}>
        <Icon size={Math.round(S * 0.42)} color="#FFFFFF" strokeWidth={2} />
      </View>
    </View>
  );
});

const s = StyleSheet.create({ icon: { position: "absolute", left: 0, right: 0, bottom: 0, alignItems: "center", justifyContent: "center" } });
