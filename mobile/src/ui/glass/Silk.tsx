import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { usePathname } from "expo-router";
import { StyleSheet, View } from "react-native";

import { type ThemeColors, useTheme } from "@/src/theme";

/** M-5 silk ground: each main tab has its own silk; every other screen sky silk (Light, Phase 79 REQ-1248) / aurora (Dark). */
export type Place = "home" | "bill" | "payment" | "checking" | "other";

const LIGHT: Record<Place, number> = {
  home: require("@/assets/silk/silk_home_teal.webp"),
  bill: require("@/assets/silk/silk_bill_sky.webp"),
  payment: require("@/assets/silk/silk_payment_mint.webp"),
  checking: require("@/assets/silk/silk_checking_lavender.webp"),
  other: require("@/assets/silk/silk_bill_sky.webp"),
};

const TABS = ["home", "bill", "payment", "checking"] as const, AURORA = require("@/assets/silk/aurora_dark.webp"); // Phase 79 REQ-1248: Dark's aurora depth, one still image under the veil

export function placeOf(path: string): Place {
  const first = path.split("/").filter(Boolean)[0] ?? "home";
  return (TABS as readonly string[]).includes(first) ? (first as Place) : "other";
}

export function tintOf(colors: ThemeColors, place: Place | string): string {
  if (place === "bill") return colors.tintBill;
  if (place === "payment") return colors.tintPayment;
  if (place === "checking") return colors.tintChecking;
  return colors.tintHome;
}

export const DARK_TINT = 0.12; // D-27 Flux Dark: the near-black ground (#05060A, `surface`) with the tab's own silk as a faint tint (12 %)

export function useSilk(): { image: number; place: Place; faint: number } {
  const { scheme } = useTheme();
  const place = placeOf(usePathname());
  return { image: LIGHT[place], place, faint: scheme === "dark" ? DARK_TINT : 1 };
}

/** The screen's silk, with a veil so text on it keeps 4.5:1; Light adds a gentle rose bloom from the top right (Phase 84). */
export function Silk() {
  const { colors } = useTheme();
  const { image, faint } = useSilk();
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, { backgroundColor: colors.surface }]}>
      <Image source={faint === 1 ? image : AURORA} contentFit="cover" style={[StyleSheet.absoluteFill, { opacity: faint === 1 ? 1 : 0.6 }]} transition={250} />
      <View style={[StyleSheet.absoluteFill, { backgroundColor: faint === 1 ? colors.silkVeil : "rgba(5,6,10,0.35)" }]} />
      {faint === 1 ? <LinearGradient colors={[colors.bloom, "transparent"]} start={{ x: 1, y: 0 }} end={{ x: 0.35, y: 0.45 }} style={StyleSheet.absoluteFill} /> : null}
    </View>
  );
}
