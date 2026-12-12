import { LinearGradient } from "expo-linear-gradient";
import { Plus } from "lucide-react-native";
import { StyleSheet, View } from "react-native";
import Svg, { Circle, Defs, Ellipse, RadialGradient, Stop, LinearGradient as SvgGradient } from "react-native-svg";

import { useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";

const SIZE = 60;
const RAINBOW = ["#FF9AA8", "#FFD59A", "#C9F2A8", "#9FE6E0", "#A9CBFF", "#D9B8FF"];

export function PlusBubble({ onPress }: { onPress: () => void }) {
  const { colors, scheme } = useTheme();
  const glass: [string, string] = scheme === "dark" ? ["rgba(255,255,255,0.26)", "rgba(255,255,255,0.08)"] : ["rgba(255,255,255,0.98)", "rgba(255,255,255,0.6)"];
  return (
    <Press testID="tab-plus" label="Naya" onPress={onPress} style={[s.ball, { boxShadow: `0 8px 22px ${scheme === "dark" ? "rgba(0,0,0,0.5)" : "rgba(15,39,51,0.16)"}, 0 0 18px ${colors.bubbleGlow}` }]}>
      <LinearGradient colors={glass} start={{ x: 0.2, y: 0 }} end={{ x: 0.8, y: 1 }} style={[StyleSheet.absoluteFill, s.round]} />
      <LinearGradient colors={[colors.bubbleSheenA, "transparent", colors.bubbleSheenB]} start={{ x: 0, y: 1 }} end={{ x: 1, y: 0 }} style={[StyleSheet.absoluteFill, s.round]} />
      <Svg width={SIZE} height={SIZE} style={StyleSheet.absoluteFill}>
        <Defs>
          <SvgGradient id="rim" x1="0" y1="0" x2="1" y2="1">
            {RAINBOW.map((c, i) => (
              <Stop key={c} offset={i / (RAINBOW.length - 1)} stopColor={c} stopOpacity={0.75} />
            ))}
          </SvgGradient>
          <RadialGradient id="gloss" cx="50%" cy="50%" r="50%">
            <Stop offset="0" stopColor="#FFFFFF" stopOpacity={scheme === "dark" ? 0.35 : 0.9} />
            <Stop offset="1" stopColor="#FFFFFF" stopOpacity={0} />
          </RadialGradient>
        </Defs>
        <Circle cx={SIZE / 2} cy={SIZE / 2} r={SIZE / 2 - 1.5} stroke="url(#rim)" strokeWidth={2} fill="none" />
        <Ellipse cx={SIZE / 2} cy={SIZE * 0.27} rx={SIZE * 0.3} ry={SIZE * 0.13} fill="url(#gloss)" />
      </Svg>
      <View style={s.center}>
        <Plus size={26} color={colors.onSurface} strokeWidth={2.2} />
      </View>
    </Press>
  );
}

const s = StyleSheet.create({
  ball: { width: SIZE, height: SIZE, borderRadius: SIZE / 2 },
  round: { borderRadius: SIZE / 2 },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
});
