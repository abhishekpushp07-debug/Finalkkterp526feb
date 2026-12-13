import { useId } from "react";
import { StyleSheet } from "react-native";
import Svg, { Defs, LinearGradient, Path, Stop } from "react-native-svg";

import { useTheme } from "@/src/theme";

const at = (c: number, r: number, deg: number) => {
  const a = (deg * Math.PI) / 180;
  return [c + r * Math.cos(a), c - r * Math.sin(a)] as const;
};

/** A curved glossy sheen for a round bubble: a crescent that follows the top of the circle, plus a faint light line along the bottom rim. */
export function Sheen({ size }: { size: number }) {
  const { colors } = useTheme();
  const id = `sheen${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const c = size / 2;
  const r = c - 1.5;
  const [x1, y1] = at(c, r, 158);
  const [x2, y2] = at(c, r, 22);
  const top = `M ${x1} ${y1} A ${r} ${r} 0 0 1 ${x2} ${y2} Q ${c} ${c - r * 0.5} ${x1} ${y1} Z`;
  const [b1x, b1y] = at(c, r - 1, 228);
  const [b2x, b2y] = at(c, r - 1, 312);
  const bottom = `M ${b1x} ${b1y} A ${r - 1} ${r - 1} 0 0 0 ${b2x} ${b2y}`;
  return (
    <Svg width={size} height={size} style={StyleSheet.absoluteFill} pointerEvents="none">
      <Defs>
        <LinearGradient id={id} x1="0" y1="0" x2="0" y2="1">
          <Stop offset="0" stopColor={colors.gloss} stopOpacity={1} />
          <Stop offset="1" stopColor={colors.gloss} stopOpacity={0.05} />
        </LinearGradient>
      </Defs>
      <Path d={top} fill={`url(#${id})`} />
      <Path d={bottom} stroke={colors.gloss} strokeOpacity={0.45} strokeWidth={1.2} strokeLinecap="round" fill="none" />
    </Svg>
  );
}
