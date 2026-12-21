import { useFonts } from "expo-font";
import { Image } from "expo-image";
import { Stack, usePathname } from "expo-router";
import * as SplashScreen from "expo-splash-screen";
import { StatusBar } from "expo-status-bar";
import { useEffect, useRef, useState } from "react";
import { AppState, LogBox, StyleSheet, View } from "react-native";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { KeyboardProvider } from "react-native-keyboard-controller";
import { SafeAreaProvider } from "react-native-safe-area-context";

import { ErrorBoundary } from "@/src/components/error-boundary";
import { OfflineStrip } from "@/src/android/OfflineStrip";
import { forgetCache } from "@/src/android/sessionCache";
import { DARSHAN } from "@/src/darshan";
import { forgetFilters } from "@/src/filters/model";
import { forgetViewed } from "@/src/stories/viewed";
import { forgetBooks } from "@/src/books/book";
import { forgetOutlines } from "@/src/books/job";
import { forgetHeld } from "@/src/masters/held";
import { keepOpenedWith, keepWhere } from "@/src/deepLink";
import { closeSession, useSession } from "@/src/door";
import { clearExports } from "@/src/report/files";
import { fontFiles, loadTheme, useTheme } from "@/src/theme";
import { hideOverlay, OverlayHost } from "@/src/ui/Overlay";
import { ToastHost } from "@/src/ui/Toast";

LogBox.ignoreAllLogs(true);
void SplashScreen.preventAutoHideAsync();
const AWAY_MS = 2 * 60 * 1000;

function useCover(where: string) {
  const [covered, setCovered] = useState(false);
  const left = useRef(0);
  const at = useRef(where);
  useEffect(() => {
    at.current = where;
  }, [where]);
  useEffect(() => {
    const sub = AppState.addEventListener("change", (state) => {
      if (state !== "active") {
        if (!left.current) left.current = Date.now();
        setCovered(true);
        return;
      }
      if (left.current && Date.now() - left.current > AWAY_MS) {
        keepWhere(at.current); // Phase 82 REQ-1305 / 83 REQ-1324-1325: this screen + place reopen after the PIN, the kept answers stay
        closeSession();
      }
      left.current = 0;
      setCovered(false);
    });
    return () => sub.remove();
  }, []);
  return covered;
}

export default function RootLayout() {
  const [fontsReady] = useFonts(fontFiles);
  const [themeReady, setThemeReady] = useState(false);
  const session = useSession();
  const covered = useCover(usePathname());
  const { scheme } = useTheme();
  useEffect(() => {
    void loadTheme().finally(() => setThemeReady(true));
    void keepOpenedWith(); // F-62-2: a /report/<id> link opened before sign-in opens after the PIN
  }, []);
  useEffect(() => {
    if (session) return;
    [hideOverlay, clearExports, forgetFilters, forgetViewed, forgetBooks, forgetOutlines, forgetHeld, forgetCache].forEach((forget) => forget());
  }, [session]);
  const ready = fontsReady && themeReady;
  useEffect(() => void (ready && SplashScreen.hideAsync()), [ready]);
  if (!ready) return null;

  return (
    <GestureHandlerRootView style={s.root}>
      <SafeAreaProvider>
        <KeyboardProvider>
        <ErrorBoundary>
          <StatusBar style={session ? (scheme === "dark" ? "light" : "dark") : "light"} hidden={!session} />
          <Stack screenOptions={{ headerShown: false, animation: "fade" }}>
            <Stack.Protected guard={!session}>
              <Stack.Screen name="index" />
            </Stack.Protected>
            <Stack.Protected guard={!!session}>
              <Stack.Screen name="(shell)" />
            </Stack.Protected>
          </Stack>
          {session ? <OverlayHost /> : null}
          {session ? <ToastHost /> : null}
          {session ? <OfflineStrip /> : null}
          {/* Phase 60 pocket 3: Light ↔ Dark switches in one frame (a crossfade pane pulled muted text under 4.5:1). */}
          {covered && DARSHAN[0] ? <Image testID="darshan-cover" source={DARSHAN[0]} contentFit="cover" style={StyleSheet.absoluteFill} /> : null}
          {/* A brand without Darshan photos covers the app switcher with a plain screen (same testID). */}
          {covered && !DARSHAN[0] ? <View testID="darshan-cover" style={[StyleSheet.absoluteFill, { backgroundColor: "#0B1220" }]} /> : null}
        </ErrorBoundary>
        </KeyboardProvider>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
}

const s = StyleSheet.create({ root: { flex: 1, backgroundColor: "#000000" } });
