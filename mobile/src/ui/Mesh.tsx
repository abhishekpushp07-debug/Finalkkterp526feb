import { StyleSheet, useWindowDimensions, View } from "react-native";
import Svg, { Defs, Ellipse, RadialGradient, Stop } from "react-native-svg";

import { useTheme } from "@/src/theme";

/** The soft mesh backdrop; `tint` (a module's tone) softly colours one blob. */
export function Mesh({ tint }: { tint?: string } = {}) {
  const { colors } = useTheme();
  const { width: w, height: h } = useWindowDimensions();
  const blobs = [
    { id: "a", color: colors.meshTeal, cx: w * 0.05, cy: h * 0.06, rx: w * 0.95, ry: h * 0.42, o: 1 },
    { id: "b", color: colors.meshSky, cx: w * 1.0, cy: h * 0.3, rx: w * 0.9, ry: h * 0.42, o: 1 },
    ...(tint ? [{ id: `t${tint.replace(/[^a-zA-Z0-9]/g, "")}`, color: tint, cx: w * 0.7, cy: h * 0.12, rx: w * 0.8, ry: h * 0.3, o: 0.16 }] : []),
    { id: "c", color: colors.meshBlush, cx: w * 0.85, cy: h * 0.98, rx: w * 0.75, ry: h * 0.3, o: 0.8 },
    { id: "d", color: colors.meshTeal, cx: w * 0.0, cy: h * 0.82, rx: w * 0.8, ry: h * 0.32, o: 0.9 },
  ];
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, { backgroundColor: colors.surface }]}>
      <Svg width={w} height={h}>
        <Defs>
          {blobs.map((b) => (
            <RadialGradient key={b.id} id={b.id} cx="50%" cy="50%" r="50%">
              <Stop offset="0" stopColor={b.color} stopOpacity={b.o} />
              <Stop offset="1" stopColor={b.color} stopOpacity={0} />
            </RadialGradient>
          ))}
        </Defs>
        {blobs.map((b) => (
          <Ellipse key={b.id} cx={b.cx} cy={b.cy} rx={b.rx} ry={b.ry} fill={`url(#${b.id})`} />
        ))}
      </Svg>
    </View>
  );
}
