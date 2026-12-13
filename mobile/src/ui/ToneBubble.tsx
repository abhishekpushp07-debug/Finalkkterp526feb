import { LinearGradient } from "expo-linear-gradient";
import type { LucideIcon } from "lucide-react-native";
import { StyleSheet, View } from "react-native";

import { type Tone, useTheme } from "@/src/theme";
import { Sheen } from "@/src/ui/Sheen";

type Props = { icon: LucideIcon; tone: Tone; size?: number; shadow?: boolean; testID?: string };

/** A lucid round bubble: the tone's soft pastel tint, a curved glossy sheen and the icon in the tone's colour. */
export function ToneBubble({ icon: Icon, tone: key, size = 44, shadow = true, testID }: Props) {
  const { colors, tone, scheme } = useTheme();
  const tint = tone[key];
  const light = scheme === "light";
  return (
    <View
      testID={testID}
      style={[
        s.ball,
        {
          width: size,
          height: size,
          borderRadius: size / 2,
          backgroundColor: colors.toneBase,
          borderColor: `${tint}${light ? "38" : "52"}`,
          boxShadow: shadow ? `0 4px 12px ${tint}${light ? "24" : "30"}` : undefined,
        },
      ]}
    >
      <LinearGradient colors={[`${tint}${light ? "14" : "42"}`, `${tint}${light ? "33" : "1F"}`]} start={{ x: 0.1, y: 0 }} end={{ x: 0.9, y: 1 }} style={[StyleSheet.absoluteFill, { borderRadius: size / 2 }]} />
      <Sheen size={size} />
      <Icon size={Math.round(size * 0.46)} color={tint} strokeWidth={2} />
    </View>
  );
}

const s = StyleSheet.create({
  ball: { borderWidth: 1, alignItems: "center", justifyContent: "center", overflow: "hidden" },
});
