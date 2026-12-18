import { useId, type ComponentRef, useRef } from "react";
import type { LucideIcon } from "@/src/icons";
import { StyleSheet, View } from "react-native";
import Svg, { Circle, Defs, LinearGradient, Stop } from "react-native-svg";

import { space, type Tone, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { ToneBubble } from "@/src/ui/ToneBubble";
import { zoomFrom } from "@/src/ui/Morph";
import { Txt } from "@/src/ui/Txt";

const SIZE = 72;
const RING = 2.5;
const GAP = 2.5;

type Props = { name: string; icon: LucideIcon; tone: Tone; viewed?: boolean; onPress: () => void; testID: string };

/** Like Instagram: unviewed = gradient ring teal → sky → faint rose, a thin white / navy gap and a pastel bubble with the tone icon; viewed = a soft grey ring (REQ-152, REQ-205). */
export function StoryRing({ name, icon, tone, viewed, onPress, testID }: Props) {
  const { colors } = useTheme();
  const gid = `g${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const ringBox = useRef<ComponentRef<typeof View>>(null);
  return (
    <Press
      testID={testID}
      label={name}
      onPress={() => {
        zoomFrom(ringBox);
        onPress();
      }}
      style={s.item}
    >
      <View ref={ringBox} collapsable={false} style={s.ring} testID={`${testID}-${viewed ? "viewed" : "new"}`}>
        <Svg width={SIZE} height={SIZE} style={StyleSheet.absoluteFill}>
          <Defs>
            <LinearGradient id={gid} x1="0" y1="0" x2="1" y2="1">
              <Stop offset="0" stopColor={colors.ringA} />
              <Stop offset="0.6" stopColor={colors.ringB} />
              <Stop offset="1" stopColor={colors.ringC} />
            </LinearGradient>
          </Defs>
          <Circle cx={SIZE / 2} cy={SIZE / 2} r={SIZE / 2 - RING / 2} stroke={viewed ? colors.borderStrong : `url(#${gid})`} strokeWidth={viewed ? 1.5 : RING} fill="none" />
          <Circle cx={SIZE / 2} cy={SIZE / 2} r={SIZE / 2 - RING} fill={colors.gapRing} fillOpacity={viewed ? 0.55 : 1} />
        </Svg>
        <ToneBubble icon={icon} tone={tone} size={SIZE - 2 * (RING + GAP)} shadow={false} />
      </View>
      <Txt v="caption" lines={2} style={s.name}>
        {name}
      </Txt>
    </Press>
  );
}

const s = StyleSheet.create({
  item: { width: 84, alignItems: "center", gap: space.sm },
  ring: { width: SIZE, height: SIZE, alignItems: "center", justifyContent: "center" },
  name: { textAlign: "center" },
});
