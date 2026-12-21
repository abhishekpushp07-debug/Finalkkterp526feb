import * as Device from "expo-device";
import { LinearGradient } from "expo-linear-gradient";
import { ChevronDown } from "@/src/icons";
import { useEffect, useRef } from "react";
import { BackHandler, Platform, Pressable, StyleSheet, useWindowDimensions, View } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withTiming } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { quickLogin } from "@/src/auth/client";
import { call, openSession } from "@/src/door";
import { keepKey, readKey, type SignIn } from "@/src/keystore";
import type { Linked, Open } from "@/src/pipeline";
import { BlurView } from "expo-blur";

import { font, motion, space, themes } from "@/src/theme";
import { Sheen } from "@/src/ui/Sheen";
import { Txt } from "@/src/ui/Txt";

const IDLE_MS = 10_000;
const ROWS = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["close", "0", "none"]];
const glass = themes.light;
const deviceName = (Device.deviceName ?? Device.modelName ?? "Phone").slice(0, 40);
const KEY = 60;
const GAP = 10;
const PANEL = 0.4;

/** One lucid glass key: a soft ripple on press; silent (no system click sound) and without vibration (REQ-212). */
function Key({ digit, size, onPress }: { digit: string; size: number; onPress: () => void }) {
  const still = useReducedMotion();
  // at rest the ripple is spent (1 = gone): starting at 0 left a 45 % white disc behind every digit (Phase 60 pocket 2)
  const wave = useSharedValue(1);
  const ripple = useAnimatedStyle(() => ({ opacity: 0.45 * (1 - wave.value), transform: [{ scale: 0.4 + 0.75 * wave.value }] }));
  return (
    <Pressable
      testID={`keypad-key-${digit}`}
      android_disableSound
      onPressIn={() => {
        if (still) return;
        wave.set(0);
        wave.set(withTiming(1, { duration: motion.slow }));
      }}
      onPress={onPress}
      style={({ pressed }) => [s.key, { width: size, height: size, borderRadius: size / 2 }, s.glass, pressed && s.pressed]}
    >
      <LinearGradient pointerEvents="none" colors={["rgba(255,255,255,0.24)", "rgba(255,255,255,0)", "rgba(127,220,207,0.16)"]} locations={[0, 0.55, 1]} start={{ x: 0.2, y: 0 }} end={{ x: 0.8, y: 1 }} style={[StyleSheet.absoluteFill, { borderRadius: size / 2 }]} />
      <Sheen size={size - 2} />
      <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: size / 2 }, s.ripple, ripple]} />
      <Txt color={glass.keyText} style={s.digit}>
        {digit}
      </Txt>
    </Pressable>
  );
}

async function send(digits: string, key: string | null) {
  if (!key) {
    const a = await call<Linked>("/phone/link", { code: digits, device_name: deviceName });
    if (a.kind === "ok") await keepKey(a.data.device_key);
    return;
  }
  const a = await call<Open>("/phone/open", { device_key: key, pin: digits });
  if (a.kind === "ok") openSession({ token: a.data.token, person: a.data.person });
}

/** `signIn`: a remembered website sign-in (D-17): 4 digits = its PIN, sent to the website login; a refusal shows nothing. */
export function Keypad({ onClose, signIn }: { onClose: () => void; signIn?: SignIn | null }) {
  const insets = useSafeAreaInsets();
  const { height } = useWindowDimensions();
  const panel = Math.round(height * PANEL);
  // 60 dp keys; a short screen shrinks them so all four rows stay inside the panel.
  const size = Math.min(KEY, Math.floor((panel - insets.bottom - space.md * 2 - GAP * 3) / 4));
  const digits = useRef("");
  const key = useRef<string | null>(null);
  const busy = useRef(true);
  const idle = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  useEffect(() => {
    void readKey().then((k) => {
      key.current = k;
      busy.current = false;
    });
    const back = BackHandler.addEventListener("hardwareBackPress", () => {
      digits.current = "";
      onClose();
      return true;
    });
    return () => {
      back.remove();
      clearTimeout(idle.current);
      digits.current = "";
    };
  }, [onClose]);

  const press = (d: string) => {
    if (busy.current) return;
    clearTimeout(idle.current);
    idle.current = setTimeout(() => (digits.current = ""), IDLE_MS);
    digits.current += d;
    if (digits.current.length < (signIn || key.current ? 4 : 8)) return;
    const typed = digits.current;
    digits.current = "";
    busy.current = true;
    void (signIn ? quickLogin(signIn, typed) : send(typed, key.current))
      .then(readKey)
      .then((k) => {
        key.current = k;
        busy.current = false;
      });
  };

  return (
    <View testID="keypad" pointerEvents="box-none" style={StyleSheet.absoluteFill}>
      {/* REQ-221: the keys sit in the lower 40 % on a soft frosted panel, so the deity's face and body above stay clear. */}
      <View testID="keypad-panel" style={[s.panel, { height: panel, paddingBottom: insets.bottom + space.md }]}>
        {Platform.OS === "android" ? null : <BlurView intensity={24} tint="dark" style={StyleSheet.absoluteFill} />}
        <LinearGradient pointerEvents="none" colors={["rgba(255,255,255,0.30)", "rgba(170,225,225,0.12)", "rgba(10,22,38,0.34)"]} locations={[0, 0.3, 1]} style={StyleSheet.absoluteFill} />
      {ROWS.map((row) => (
        <View key={row.join()} style={[s.row, { gap: size * 0.5 }]}>
          {row.map((k) =>
            k === "none" ? (
              <View key={k} style={[s.key, { width: size, height: size }]} />
            ) : k === "close" ? (
              <Pressable
                key={k}
                testID="keypad-back"
                android_disableSound
                onPress={() => {
                  digits.current = "";
                  onClose();
                }}
                style={[s.key, { width: size, height: size }]}
              >
                <ChevronDown size={24} color={glass.keyText} />
              </Pressable>
            ) : (
              <Key key={k} digit={k} size={size} onPress={() => press(k)} />
            ),
          )}
        </View>
      ))}
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  panel: {
    position: "absolute",
    left: 0,
    right: 0,
    bottom: 0,
    alignItems: "center",
    justifyContent: "center",
    gap: GAP,
    paddingTop: space.md,
    borderTopLeftRadius: 32,
    borderTopRightRadius: 32,
    borderTopWidth: 1, overflow: "hidden",
    borderColor: "rgba(255,255,255,0.8)", // Phase 84: white top-edge highlight + soft teal / rose lift
    boxShadow: "inset 0 1px 0 rgba(255,255,255,0.6), 0 -12px 30px rgba(240,100,122,0.16), 0 -4px 16px rgba(59,184,172,0.18)",
  },
  row: { flexDirection: "row" },
  key: { alignItems: "center", justifyContent: "center" },
  // Phase 60 pocket 2: dark glass (was white 14 %) so the white digits keep ≥ 4.5:1 over the bright Darshan
  glass: { backgroundColor: "rgba(10,22,38,0.46)", borderWidth: 1, borderColor: glass.keyRim, boxShadow: "inset 0 1px 0 rgba(255,255,255,0.5), 0 8px 20px rgba(8,30,48,0.26), 0 4px 14px -4px rgba(240,100,122,0.18)", overflow: "hidden" },
  pressed: { backgroundColor: "rgba(255,255,255,0.24)", transform: [{ scale: 0.97 }] },
  ripple: { backgroundColor: "rgba(255,255,255,0.7)" },
  digit: { fontSize: 27, lineHeight: 32, fontFamily: font("Medium"), textShadowColor: "rgba(0,0,0,0.45)", textShadowRadius: 6, textShadowOffset: { width: 0, height: 1 } },
});
