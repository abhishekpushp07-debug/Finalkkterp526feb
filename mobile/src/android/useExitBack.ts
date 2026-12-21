import { useFocusEffect } from "expo-router";
import { useCallback, useRef } from "react";
import { Alert, BackHandler, Platform } from "react-native";

import { toast } from "@/src/ui/Toast";

/**
 * Phase 82 REQ-1300: Android Back on Home (nothing open over it — a sheet's own Back handler comes later and wins):
 * the first press says how to leave, a second press within 2 s asks "App band karein?" (Haan → the app closes).
 */
export const EXIT_WINDOW_MS = 2000;

/** What one Back press on Home does, given the time of the last one (pure, unit-tested). */
export const exitStep = (now: number, last: number): "hint" | "ask" => (last > 0 && now - last <= EXIT_WINDOW_MS ? "ask" : "hint");

export function useExitBack() {
  const last = useRef(0);
  useFocusEffect(
    useCallback(() => {
      if (Platform.OS !== "android") return;
      const sub = BackHandler.addEventListener("hardwareBackPress", () => {
        const now = Date.now();
        if (exitStep(now, last.current) === "hint") {
          last.current = now;
          toast("Band karne ke liye phir se Back dabaiye");
          return true;
        }
        last.current = 0;
        Alert.alert("App band karein?", undefined, [
          { text: "Nahi", style: "cancel" },
          { text: "Haan", onPress: () => BackHandler.exitApp() },
        ]);
        return true;
      });
      return () => sub.remove();
    }, []),
  );
}
