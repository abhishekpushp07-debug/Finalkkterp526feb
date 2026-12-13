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
const NAVY = require("@/assets/silk/silk_dark_navy.webp");
const CHAMPAGNE = require("@/assets/silk/silk_dark_champagne.webp");
const DARK: Record<Place, number> = { home: NAVY, bill: NAVY, payment: NAVY, checking: CHAMPAGNE, other: CHAMPAGNE };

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

export function useSilk(): { image: number; place: Place } {
  const { scheme } = useTheme();
  const place = placeOf(usePathname());
  return { image: (scheme === "dark" ? DARK : LIGHT)[place], place };
}

/** The screen's silk, with a veil so text on it keeps 4.5:1. */
export function Silk() {
  const { colors } = useTheme();
  const { image } = useSilk();
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, { backgroundColor: colors.surface }]}>
      <Image source={image} contentFit="cover" style={StyleSheet.absoluteFill} transition={250} />
      <View style={[StyleSheet.absoluteFill, { backgroundColor: colors.silkVeil }]} />
    </View>
  );
}
