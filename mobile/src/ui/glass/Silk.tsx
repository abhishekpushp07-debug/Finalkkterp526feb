import { Image } from "expo-image";
import { usePathname } from "expo-router";
import { StyleSheet, View } from "react-native";

import { type ThemeColors, useTheme } from "@/src/theme";

/** M-5 silk ground: each main tab has its own silk; every other screen pearl (Light) / champagne (Dark). */
export type Place = "home" | "bill" | "payment" | "checking" | "other";

const LIGHT: Record<Place, number> = {
  home: require("@/assets/silk/silk_home_teal.webp"),
  bill: require("@/assets/silk/silk_bill_sky.webp"),
  payment: require("@/assets/silk/silk_payment_mint.webp"),
  checking: require("@/assets/silk/silk_checking_lavender.webp"),
  other: require("@/assets/silk/silk_pearl_neutral.webp"),
};

const TABS = ["home", "bill", "payment", "checking"] as const;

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

/** D-27 Flux Dark: the near-black ground (#05060A, `surface`) with the tab's own silk as a faint tint (12 %). */
export const DARK_TINT = 0.12;

export function useSilk(): { image: number; place: Place; faint: number } {
  const { scheme } = useTheme();
  const place = placeOf(usePathname());
  return { image: LIGHT[place], place, faint: scheme === "dark" ? DARK_TINT : 1 };
}

/** The screen's silk, with a veil so text on it keeps 4.5:1. */
export function Silk() {
  const { colors } = useTheme();
  const { image, faint } = useSilk();
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, { backgroundColor: colors.surface }]}>
      <Image source={image} contentFit="cover" style={[StyleSheet.absoluteFill, { opacity: faint }]} transition={250} />
      {/* Light: the veil keeps text at 4.5:1. Flux Dark: a near-black veil keeps the faint tint close to #05060A. */}
      <View style={[StyleSheet.absoluteFill, { backgroundColor: faint === 1 ? colors.silkVeil : "rgba(5,6,10,0.35)" }]} />
    </View>
  );
}
