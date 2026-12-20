import type { LucideIcon } from "@/src/icons";
import { memo } from "react";
import { Image, StyleSheet, View } from "react-native";

import { type Tone, useTheme } from "@/src/theme";
import { toneDeep } from "@/src/ui/orbTone";

/** F-79b Q-1241: the static liquid orb pre-rendered once per tone and theme (scripts/p79/orbs79.mjs, level 0.68) for long lists. */
const ORBS: Record<"light" | "dark", Record<Tone, number>> = {
  light: {
    navy: require("@/assets/orbs/orb_light_navy.png"), teal: require("@/assets/orbs/orb_light_teal.png"), blue: require("@/assets/orbs/orb_light_blue.png"), green: require("@/assets/orbs/orb_light_green.png"),
    purple: require("@/assets/orbs/orb_light_purple.png"), rose: require("@/assets/orbs/orb_light_rose.png"), gold: require("@/assets/orbs/orb_light_gold.png"), slate: require("@/assets/orbs/orb_light_slate.png"),
  },
  dark: {
    navy: require("@/assets/orbs/orb_dark_navy.png"), teal: require("@/assets/orbs/orb_dark_teal.png"), blue: require("@/assets/orbs/orb_dark_blue.png"), green: require("@/assets/orbs/orb_dark_green.png"),
    purple: require("@/assets/orbs/orb_dark_purple.png"), rose: require("@/assets/orbs/orb_dark_rose.png"), gold: require("@/assets/orbs/orb_dark_gold.png"), slate: require("@/assets/orbs/orb_dark_slate.png"),
  },
};

/** One image + the existing icon on it (white, in the liquid); the glow beneath stays a plain shadow. */
export const OrbImage = memo(function OrbImage({ tone, icon: Icon, size: S = 44, testID }: { tone: Tone; icon: LucideIcon; size?: number; testID?: string }) {
  const { scheme } = useTheme();
  const dark = scheme === "dark";
  return (
    <View testID={testID} style={{ width: S, height: S, borderRadius: S / 2, boxShadow: `0 ${S * 0.12}px ${S * 0.32}px ${toneDeep[tone][0]}${dark ? "88" : "55"}` }} importantForAccessibility="no-hide-descendants" accessibilityElementsHidden>
      <Image source={ORBS[dark ? "dark" : "light"][tone]} style={[StyleSheet.absoluteFill, { width: S, height: S }]} />
      <View style={[s.icon, { top: S * 0.18 }]}>
        <Icon size={Math.round(S * 0.42)} color="#FFFFFF" strokeWidth={2} />
      </View>
    </View>
  );
});

const s = StyleSheet.create({ icon: { position: "absolute", left: 0, right: 0, bottom: 0, alignItems: "center", justifyContent: "center" } });
