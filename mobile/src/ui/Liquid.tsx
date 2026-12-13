import { LinearGradient } from "expo-linear-gradient";
import { useState } from "react";
import { StyleSheet, View } from "react-native";

import { useTheme } from "@/src/theme";
import { Lens } from "@/src/ui/glass/Lens";

/** The glossy teal → sky liquid fill of a main pill, now a lens pill (M-2 without the refraction copy); text in `colors.ink`. */
export function LiquidFill({ round }: { round: number }) {
  const { colors } = useTheme();
  const [size, setSize] = useState<{ w: number; h: number } | null>(null);
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: round, overflow: "hidden" }]} onLayout={(e) => setSize({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height })}>
      <LinearGradient colors={[colors.ringA, colors.ringB]} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={StyleSheet.absoluteFill} />
      {size ? <Lens width={size.w} height={size.h} refract={false} clear /> : null}
    </View>
  );
}
