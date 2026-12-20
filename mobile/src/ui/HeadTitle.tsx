import { useState } from "react";
import { StyleSheet, View } from "react-native";

import { Txt } from "@/src/ui/Txt";

/** Rough width of a title at 20 px bold (mixed case): about 0.6 em a letter, 0.3 for a space. */
const width = (t: string) => [...t].reduce((n, ch) => n + (ch === " " ? 0.3 : 0.6), 0) * 20;

/**
 * Phase 70 (REQ-1065, Finance review: "Company Money Su…" at 360): a screen title that does not fit its line wraps to
 * two lines at 16 / 19 instead of being cut; it still fits the 64-high bar with the period under it. The compact bar
 * (Phase 69, scrolled down) keeps one line.
 */
export function HeadTitle({ title, testID, compact }: { title: string; testID: string; compact?: boolean }) {
  const [room, setRoom] = useState(0);
  const two = !compact && room > 0 && width(title) > room;
  return (
    <View onLayout={(e) => setRoom(e.nativeEvent.layout.width)}>
      <Txt v="title" lines={two ? 2 : 1} testID={testID} style={compact ? s.compact : two ? s.two : undefined}>
        {title}
      </Txt>
    </View>
  );
}

const s = StyleSheet.create({
  compact: { fontSize: 22, lineHeight: 28 },
  two: { fontSize: 16, lineHeight: 19 },
});
