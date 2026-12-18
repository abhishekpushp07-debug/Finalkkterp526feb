import { useSyncExternalStore } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { FadeInDown, FadeOutDown } from "react-native-reanimated";

import { ease } from "@/src/motion";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { motion, radius, space, useTheme } from "@/src/theme";
import { BAR_HEIGHT } from "@/src/ui/BottomBar";
import { Txt } from "@/src/ui/Txt";

let text: string | null = null;
let timer: ReturnType<typeof setTimeout> | undefined;
const listeners = new Set<() => void>();
const subscribe = (fn: () => void) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};
const set = (next: string | null) => {
  text = next;
  listeners.forEach((fn) => fn());
};

export function toast(line: string) {
  clearTimeout(timer);
  set(line);
  timer = setTimeout(() => set(null), 3200);
}

export function ToastHost() {
  const line = useSyncExternalStore(subscribe, () => text, () => text);
  const insets = useSafeAreaInsets();
  const { colors, scheme } = useTheme();
  if (!line) return null;
  return (
    <View pointerEvents="none" style={[s.wrap, { bottom: insets.bottom + BAR_HEIGHT + 44 }]}>
      <Animated.View
        key={line}
        // Phase 59 pocket 10: slides up in (180 ms ease-out), slides down out (150 ms)
        entering={FadeInDown.duration(motion.fade).easing(ease)}
        exiting={FadeOutDown.duration(motion.fast)}
        testID="toast"
        style={[s.card, { backgroundColor: colors.sheet, borderColor: colors.rim, boxShadow: `0 0 18px ${colors.bubbleGlow}, 0 8px 22px ${scheme === "dark" ? "rgba(0,0,0,0.4)" : "rgba(15,39,51,0.12)"}` }]}
      >
        <View style={[s.dot, { backgroundColor: colors.teal }]} />
        <Txt v="label" testID="toast-line" style={s.grow}>
          {line}
        </Txt>
      </Animated.View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { position: "absolute", left: space.lg, right: space.lg, alignItems: "center" },
  card: { flexDirection: "row", alignItems: "center", gap: space.sm, borderRadius: radius.pill, borderWidth: 1, paddingHorizontal: space.lg, paddingVertical: space.md, maxWidth: 420 },
  dot: { width: 8, height: 8, borderRadius: 4 },
  grow: { flexShrink: 1 },
});
