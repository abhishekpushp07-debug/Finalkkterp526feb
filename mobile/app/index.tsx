import { Image } from "expo-image";
import { useCallback, useEffect, useState } from "react";
import { StyleSheet, useWindowDimensions, View } from "react-native";
import { GestureDetector, useCompetingGestures, useLongPressGesture, usePanGesture } from "react-native-gesture-handler";
import Animated, { Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withDelay, withSequence, withTiming } from "react-native-reanimated";
import { scheduleOnRN } from "react-native-worklets";

import { Welcome } from "@/src/auth/Welcome";
import { BRAND } from "@/src/brand";
import { DARSHAN } from "@/src/darshan";
import { Keypad } from "@/src/Keypad";
import { readKey, readSignIn, type SignIn } from "@/src/keystore";
import { HoldLiquid, useHoldValues } from "@/src/ui/flux/HoldLiquid";
import { Silk } from "@/src/ui/glass/Silk";

const LAST = DARSHAN.length - 1;

/** What the 2-second hold opens (D-15): quick PIN for a remembered sign-in, the link-code keypad, or the Welcome sheet. */
type Door = { kind: "none" } | { kind: "quick"; signIn: SignIn } | { kind: "keypad" } | { kind: "welcome" };
const NONE: Door = { kind: "none" };

async function doorOf(): Promise<Door> {
  const signIn = await readSignIn();
  if (signIn) return { kind: "quick", signIn };
  if (await readKey()) return { kind: "keypad" };
  return { kind: "welcome" };
}

export default function Darshan() {
  const { width, height } = useWindowDimensions();
  const still = useReducedMotion();
  const [shown, setShown] = useState(0);
  const [door, setDoor] = useState<Door>(NONE);
  const page = useSharedValue(0);
  const x = useSharedValue(0);
  const close = useCallback(() => setDoor(NONE), []);
  const linkCode = useCallback(() => setDoor({ kind: "keypad" }), []);
  const open = useCallback(() => void doorOf().then(setDoor), []);
  // Phase 43 (REQ-431): a brand without Darshan has no hidden door. On open it goes straight to what the hold would
  // open: the quick PIN on a plain lock screen, the link-code keypad, or the Welcome sheet.
  const [looked, setLooked] = useState(BRAND.darshan);
  useEffect(() => {
    if (BRAND.darshan) return;
    void doorOf().then((d) => {
      setDoor(d.kind === "welcome" ? NONE : d);
      setLooked(true);
    });
  }, []);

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
  // D-25: the hold timing and door are unchanged; only after 300 ms does the liquid rise (nothing visible before), early release drains it.
  const v = useHoldValues();
  const fired = useSharedValue(0);
  const rise = { duration: 1700, easing: Easing.inOut(Easing.quad) };
  const hold = useLongPressGesture({
    minDuration: 2000,
    onBegin: () => {
      fired.set(0);
      v.ripple.set(0);
      if (still) return;
      v.show.set(withDelay(300, withTiming(1, { duration: 220 })));
      v.level.set(withSequence(withTiming(0, { duration: 0 }), withDelay(300, withTiming(1, rise))));
      v.orbit.set(withSequence(withTiming(0, { duration: 0 }), withDelay(300, withTiming(1, rise))));
    },
    onActivate: () => {
      fired.set(1);
      if (still) {
        v.level.set(1);
        v.show.set(1);
      }
      v.ripple.set(withTiming(1, { duration: still ? 0 : 650 }));
      v.show.set(withDelay(450, withTiming(0, { duration: still ? 0 : 300 })));
      scheduleOnRN(open);
    },
    onFinalize: () => {
      if (fired.value) return;
      v.level.set(withTiming(0, { duration: still ? 0 : 380 }));
      v.orbit.set(v.orbit.value);
      v.show.set(withDelay(still ? 0 : 220, withTiming(0, { duration: still ? 0 : 260 })));
    },
  });
  const gesture = useCompetingGestures(pan, hold);
  const row = useAnimatedStyle(() => ({ transform: [{ translateX: x.value }] }));

  const shut = door.kind === "none" || door.kind === "welcome";
  return (
    <View style={s.root}>
      {BRAND.darshan ? (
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
      ) : (
        <View testID="front-plain" style={s.root}>
          <Silk />
        </View>
      )}
      {BRAND.darshan ? <HoldLiquid v={v} still={still} /> : null}
      {door.kind === "quick" ? <Keypad signIn={door.signIn} onClose={close} /> : null}
      {door.kind === "keypad" ? <Keypad onClose={close} /> : null}
      {/* A brand without Darshan has the Welcome sheet as its front: closing it shows it again. */}
      {door.kind === "welcome" || (!BRAND.darshan && looked && shut) ? <Welcome key={door.kind} onClose={BRAND.darshan ? close : () => setDoor((d) => (d.kind === "welcome" ? NONE : { kind: "welcome" }))} onLinkCode={linkCode} /> : null}
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1, backgroundColor: "#000000", overflow: "hidden" },
  photo: { position: "absolute", top: 0 },
});
