import type { LucideIcon } from "lucide-react-native";
import { StyleSheet, View } from "react-native";
import Svg, { Circle, Defs, LinearGradient, Stop } from "react-native-svg";

import { space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

const SIZE = 70;

type Props = { name: string; icon: LucideIcon; viewed?: boolean; onPress: () => void; testID: string };

/** Unviewed: gradient ring teal → sky with a faint rose; viewed: a soft grey ring (REQ-152). */
export function StoryRing({ name, icon: Icon, viewed, onPress, testID }: Props) {
  const { colors } = useTheme();
  return (
    <Press testID={testID} label={name} onPress={onPress} style={s.item}>
      <View style={s.ring} testID={`${testID}-${viewed ? "viewed" : "new"}`}>
        <Svg width={SIZE} height={SIZE} style={StyleSheet.absoluteFill}>
          <Defs>
            <LinearGradient id="story" x1="0" y1="0" x2="1" y2="1">
              <Stop offset="0" stopColor={colors.ringA} />
              <Stop offset="0.6" stopColor={colors.ringB} />
              <Stop offset="1" stopColor={colors.ringC} />
            </LinearGradient>
          </Defs>
          <Circle cx={SIZE / 2} cy={SIZE / 2} r={SIZE / 2 - 1.75} stroke={viewed ? colors.borderStrong : "url(#story)"} strokeWidth={viewed ? 1.5 : 2.5} fill="none" />
        </Svg>
        <View style={[s.face, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
          <Icon size={26} color={viewed ? colors.muted : colors.onSurface} strokeWidth={1.8} />
        </View>
      </View>
      <Txt v="caption" lines={2} style={s.name}>
        {name}
      </Txt>
    </Press>
  );
}

const s = StyleSheet.create({
  item: { width: 84, alignItems: "center", gap: space.xs + 2 },
  ring: { width: SIZE, height: SIZE, alignItems: "center", justifyContent: "center" },
  face: { width: SIZE - 10, height: SIZE - 10, borderRadius: (SIZE - 10) / 2, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  name: { textAlign: "center" },
});
