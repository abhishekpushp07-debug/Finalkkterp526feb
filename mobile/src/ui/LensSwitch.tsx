import type { LucideIcon } from "@/src/icons";
import { useState } from "react";
import { Pressable, StyleSheet, View } from "react-native";

import { font, useTheme } from "@/src/theme";
import { SlidingBubble } from "@/src/ui/Bubble";
import { Mag } from "@/src/ui/glass/Mag";
import { Track } from "@/src/ui/glass/Material";
import { Txt } from "@/src/ui/Txt";

type Side = { text: string; Icon?: LucideIcon };
type Props = { on: boolean; onChange: (on: boolean) => void; off: Side; at: Side; testID: string; label: string; small?: boolean };

/**
 * Phase 79 REQ-1240 / 1241: a two-choice segmented control (Light / Dark as sun / moon, Cards / Table) — the glass track with the droplet
 * lens over the chosen side. One tap anywhere flips it (it is a switch to assistive tech), so it keeps the old switch's
 * testID and behaviour.
 */
export function LensSwitch({ on, onChange, off, at, testID, label, small }: Props) {
  const { colors } = useTheme();
  const [w, setW] = useState(0);
  const h = small ? 30 : 40;
  const half = w / 2;
  return (
    <Pressable testID={testID} accessibilityRole="switch" accessibilityLabel={label} accessibilityState={{ checked: on }} aria-checked={on} hitSlop={7} onPress={() => onChange(!on)} onLayout={(e) => setW(e.nativeEvent.layout.width)} style={[s.track, { height: h, width: small ? 148 : off.text ? 184 : 112, borderRadius: h / 2 }]}>
      <Track radius={h / 2} seg />
      <SlidingBubble frame={w ? { x: on ? half : 0, w: half } : undefined} top={-3} height={h + 6} />
      {[off, at].map((side, i) => {
        const here = (i === 1) === on;
        return (
          <View key={i} style={[s.half, { paddingHorizontal: small ? 10 : 14 }]}>
            <Mag on={here}>
              <View style={s.word}>
                {side.Icon ? <side.Icon size={small ? 12 : 15} color={here ? colors.onSurface : colors.inactive} /> : null}
                {side.text ? (
                  <Txt v="caption" color={here ? colors.onSurface : colors.inactive} style={here ? s.onWord : undefined} lines={1}>
                    {side.text}
                  </Txt>
                ) : null}
              </View>
            </Mag>
          </View>
        );
      })}
    </Pressable>
  );
}

const s = StyleSheet.create({
  track: { flexDirection: "row", alignItems: "center" },
  half: { flex: 1, alignItems: "center", justifyContent: "center" },
  word: { flexDirection: "row", alignItems: "center", gap: 5 },
  onWord: { fontFamily: font("Bold") },
});
