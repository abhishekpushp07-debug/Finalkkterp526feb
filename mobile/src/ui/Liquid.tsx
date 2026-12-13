import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet } from "react-native";

import { useTheme } from "@/src/theme";

/** The glossy teal → sky liquid fill of a main pill (put inside a pill with overflow hidden; text in `colors.ink`). */
export function LiquidFill({ round }: { round: number }) {
  const { colors } = useTheme();
  return (
    <>
      <LinearGradient pointerEvents="none" colors={[colors.ringA, colors.ringB]} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={[StyleSheet.absoluteFill, { borderRadius: round }]} />
      <LinearGradient pointerEvents="none" colors={[colors.gloss, "transparent"]} locations={[0, 0.6]} style={[s.lens, { borderRadius: round }]} />
    </>
  );
}

const s = StyleSheet.create({
  lens: { position: "absolute", top: 1, left: "5%", right: "5%", height: "60%" },
});
