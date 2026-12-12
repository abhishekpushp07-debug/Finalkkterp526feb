import * as Device from "expo-device";
import { ChevronDown } from "lucide-react-native";
import { useEffect, useRef } from "react";
import { BackHandler, Pressable, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { call, openSession } from "@/src/door";
import { keepKey, readKey } from "@/src/keystore";
import type { Linked, Open } from "@/src/pipeline";
import { font, themes } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

const IDLE_MS = 10_000;
const ROWS = [["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["close", "0", "none"]];
const glass = themes.light;
const deviceName = (Device.deviceName ?? Device.modelName ?? "Phone").slice(0, 40);

async function send(digits: string, key: string | null) {
  if (!key) {
    const a = await call<Linked>("/phone/link", { code: digits, device_name: deviceName });
    if (a.kind === "ok") await keepKey(a.data.device_key);
    return;
  }
  const a = await call<Open>("/phone/open", { device_key: key, pin: digits });
  if (a.kind === "ok") openSession({ token: a.data.token, person: a.data.person });
}

export function Keypad({ onClose }: { onClose: () => void }) {
  const insets = useSafeAreaInsets();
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
    if (digits.current.length < (key.current ? 4 : 8)) return;
    const typed = digits.current;
    digits.current = "";
    busy.current = true;
    void send(typed, key.current)
      .then(readKey)
      .then((k) => {
        key.current = k;
        busy.current = false;
      });
  };

  return (
    <View testID="keypad" style={[StyleSheet.absoluteFill, s.wrap, { paddingBottom: insets.bottom + 28 }]}>
      <View style={s.dim} pointerEvents="none" />
      {ROWS.map((row) => (
        <View key={row.join()} style={s.row}>
          {row.map((k) =>
            k === "none" ? (
              <View key={k} style={s.key} />
            ) : k === "close" ? (
              <Pressable
                key={k}
                testID="keypad-back"
                accessibilityLabel="Back"
                onPress={() => {
                  digits.current = "";
                  onClose();
                }}
                style={s.key}
              >
                <ChevronDown size={30} color={glass.keyText} strokeWidth={1.6} />
              </Pressable>
            ) : (
              <Pressable key={k} testID={`keypad-key-${k}`} onPress={() => press(k)} style={({ pressed }) => [s.key, s.glass, pressed && s.pressed]}>
                <Txt color={glass.keyText} style={s.digit}>
                  {k}
                </Txt>
              </Pressable>
            ),
          )}
        </View>
      ))}
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { justifyContent: "flex-end", alignItems: "center", gap: 18 },
  dim: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, backgroundColor: "rgba(4,10,20,0.38)" },
  row: { flexDirection: "row", gap: 28 },
  key: { width: 76, height: 76, borderRadius: 38, alignItems: "center", justifyContent: "center" },
  glass: { backgroundColor: glass.keyFill, borderWidth: 1, borderColor: glass.keyRim, boxShadow: "0 6px 18px rgba(0,0,0,0.18)" },
  pressed: { backgroundColor: "rgba(255,255,255,0.38)", transform: [{ scale: 0.97 }] },
  digit: { fontSize: 32, lineHeight: 40, fontFamily: font("Regular") },
});
