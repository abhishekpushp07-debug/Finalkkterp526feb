import { useId } from "react";
import { View } from "react-native";
import Svg, { Circle, Defs, Ellipse, RadialGradient, Stop } from "react-native-svg";

import { useTheme } from "@/src/theme";
import { IrisRim, svgId } from "@/src/ui/flux/Iris";

/** Pocket 2: the pearl knob — milky radial (#F4F2FA centre → lilac edge), inner soft glow, iridescent edge ring, slight shadow. */
export function Pearl({ size }: { size: number }) {
  const { scheme } = useTheme();
  const id = svgId(useId());
  const dark = scheme === "dark";
  const r = size / 2;
  return (
    <View pointerEvents="none" style={{ width: size, height: size, borderRadius: r, boxShadow: dark ? "0 3px 8px rgba(0,0,0,0.55)" : "0 3px 8px rgba(15,39,51,0.20)" }}>
      <Svg width={size} height={size}>
        <Defs>
          <RadialGradient id={`${id}p`} cx="42%" cy="38%" r="62%">
            <Stop offset="0" stopColor="#FFFFFF" />
            <Stop offset="0.45" stopColor="#F4F2FA" />
            <Stop offset="0.82" stopColor="#DCD3EE" />
            <Stop offset="1" stopColor="#B9A8E0" />
          </RadialGradient>
          <RadialGradient id={`${id}g`} cx="50%" cy="50%" r="50%">
            <Stop offset="0" stopColor="#FFFFFF" stopOpacity={0.95} />
            <Stop offset="1" stopColor="#FFFFFF" stopOpacity={0} />
          </RadialGradient>
        </Defs>
        <Circle cx={r} cy={r} r={r - 0.5} fill={`url(#${id}p)`} />
        <Ellipse cx={r * 0.72} cy={r * 0.62} rx={r * 0.42} ry={r * 0.3} fill={`url(#${id}g)`} />
        <Ellipse cx={r * 1.25} cy={r * 1.48} rx={r * 0.32} ry={r * 0.12} fill="#FFFFFF" opacity={0.35} />
        {/* The bright specular dot, top-left (light from the top-left). */}
        <Circle cx={r * 0.62} cy={r * 0.55} r={Math.max(1.2, r * 0.17)} fill="#FFFFFF" />
      </Svg>
      <IrisRim width={size} height={size} radius={r} stroke={Math.max(1.1, size * 0.05)} />
    </View>
  );
}
