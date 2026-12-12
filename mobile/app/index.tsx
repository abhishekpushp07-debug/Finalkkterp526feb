import { Image } from "expo-image";
import { useCallback, useState } from "react";
import { StyleSheet, useWindowDimensions, View } from "react-native";
import { GestureDetector, useCompetingGestures, useLongPressGesture, usePanGesture } from "react-native-gesture-handler";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withTiming } from "react-native-reanimated";
import { scheduleOnRN } from "react-native-worklets";

import { DARSHAN } from "@/src/darshan";
import { Keypad } from "@/src/Keypad";

const LAST = DARSHAN.length - 1;

export default function Darshan() {
  const { width, height } = useWindowDimensions();
  const still = useReducedMotion();
  const [shown, setShown] = useState(0);
  const [keypad, setKeypad] = useState(false);
  const page = useSharedValue(0);
  const x = useSharedValue(0);
  const closeKeypad = useCallback(() => setKeypad(false), []);

  const pan = usePanGesture({
    activeOffsetX: [-12, 12],
    onUpdate: (e) => {
      x.set(-page.value * width + e.translationX);
    },
    onDeactivate: (e) => {
      const step = e.translationX < -width * 0.18 || e.velocityX < -600 ? 1 : e.translationX > width * 0.18 || e.velocityX > 600 ? -1 : 0;
      const next = Math.min(LAST, Math.max(0, page.value + step));
      page.set(next);
      x.set(withTiming(-next * width, { duration: still ? 0 : 220 }));
      scheduleOnRN(setShown, next);
    },
  });
  const hold = useLongPressGesture({ minDuration: 2000, onActivate: () => scheduleOnRN(setKeypad, true) });
  const gesture = useCompetingGestures(pan, hold);
  const row = useAnimatedStyle(() => ({ transform: [{ translateX: x.value }] }));

  return (
    <View style={s.root}>
      <GestureDetector gesture={gesture}>
        <View testID="darshan-photo" style={s.root}>
          <Animated.View style={[{ width: width * DARSHAN.length, height }, row]}>
            {DARSHAN.map((src, i) =>
              Math.abs(i - shown) <= 1 ? (
                <Image
                  key={i}
                  testID={`darshan-photo-${String(i + 1).padStart(2, "0")}`}
                  source={src}
                  contentFit="cover"
                  draggable={false}
                  style={[s.photo, { left: i * width, width, height }]}
                />
              ) : null,
            )}
          </Animated.View>
        </View>
      </GestureDetector>
      {keypad ? <Keypad onClose={closeKeypad} /> : null}
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: "#000000", overflow: "hidden" },
  photo: { position: "absolute", top: 0 },
});
