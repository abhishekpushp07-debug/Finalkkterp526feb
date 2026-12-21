import { useId } from "react";
import { StyleSheet, View } from "react-native";
import Svg, { Circle, Defs, Ellipse, Path, RadialGradient, Stop } from "react-native-svg";

import type { LucideIcon } from "@/src/icons";
import { useTheme } from "@/src/theme";
import { svgId } from "@/src/ui/flux/Iris";

/**
 * Phase 81 REQ-1285: the empty-state glass illustration — one clear glass droplet (white rim, top gloss, a teal caustic)
 * with two small satellite drops and the screen's icon inside. Drawn once (SVG, no blur); decorative only.
 */
export function GlassArt({ icon: Icon, size = 76 }: { icon: LucideIcon; size?: number }) {
  const { colors, scheme } = useTheme();
  const id = svgId(useId());
  const dark = scheme === "dark";
  return (
    <View style={{ width: size, height: size }} accessibilityElementsHidden importantForAccessibility="no-hide-descendants" testID="glass-art">
      <Svg width={size} height={size} viewBox="0 0 76 76">
        <Defs>
          <RadialGradient id={`${id}b`} cx="38%" cy="30%" r="75%">
            <Stop offset="0" stopColor="#FFFFFF" stopOpacity={dark ? 0.3 : 0.98} />
            <Stop offset="0.65" stopColor={dark ? "#9CCFE6" : "#E3F2F5"} stopOpacity={dark ? 0.1 : 0.7} />
            <Stop offset="1" stopColor={dark ? "#7FC8E8" : "#9CC9D3"} stopOpacity={dark ? 0.32 : 0.75} />
          </RadialGradient>
        </Defs>
        <Circle cx={36} cy={40} r={29} fill={`url(#${id}b)`} stroke={dark ? "rgba(255,255,255,0.45)" : "#FFFFFF"} strokeWidth={1.6} />
        <Ellipse cx={27} cy={23} rx={12} ry={5} fill="#FFFFFF" opacity={dark ? 0.55 : 0.95} transform="rotate(-24 27 23)" />
        <Path d="M18 52c8 9 28 10 37-1" stroke={colors.teal} strokeOpacity={0.45} strokeWidth={2} fill="none" strokeLinecap="round" />
        <Circle cx={64} cy={14} r={5.5} fill={`url(#${id}b)`} stroke={dark ? "rgba(255,255,255,0.4)" : "#FFFFFF"} strokeWidth={1} />
        <Circle cx={66} cy={64} r={3.2} fill={`url(#${id}b)`} stroke={dark ? "rgba(255,255,255,0.4)" : "#FFFFFF"} strokeWidth={0.8} />
      </Svg>
      <View style={[s.icon, { top: size * 0.05 }]}>
        <Icon size={Math.round(size * 0.32)} color={colors.teal} strokeWidth={2} />
      </View>
    </View>
  );
}

// the icon sits on the droplet's centre, 4 px left of the box's (the satellite drop takes the top-right)
const s = StyleSheet.create({ icon: { position: "absolute", left: 0, right: 4, bottom: 0, alignItems: "center", justifyContent: "center" } });
