import { Stack, useRouter } from "expo-router";
import { Platform, View } from "react-native";
import { useReducedMotion } from "react-native-reanimated";
import { type ReactNode, useEffect, useState } from "react";

import { takeWanted } from "@/src/deepLink";
import { call } from "@/src/door";
import { needsNewApp } from "@/src/pipeline";
import { ShellProvider, useShell } from "@/src/shell";
import { NewAppNeeded } from "@/src/ui/NewAppNeeded";
import { WhatsNewOnce } from "@/src/help/WhatsNew";

export const unstable_settings = { anchor: "(tabs)" };
const ALIVE_MS = 60_000;

export default function ShellLayout() {
  const still = useReducedMotion();
  useEffect(() => { const t = setInterval(() => void call("/alive"), ALIVE_MS); return () => clearInterval(t); }, []);
  return (
    <ShellProvider>
      <VersionGate>
        {/* Phase 59 D-64: the router's own push / pop. Android + web: a 220 ms fade under the Frame's 24 px slide-in
            (src/motion enterScreen), Back = the mirrored fade. iOS keeps its native push so the edge-swipe Back stays
            exactly as tested. Reduce-motion → none. */}
        <Stack screenOptions={{ headerShown: false, animation: still ? "none" : Platform.OS === "ios" ? "default" : "fade", animationDuration: 220 }}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="story/[key]" options={{ presentation: "transparentModal", animation: "fade", contentStyle: { backgroundColor: "transparent" } }} />
        </Stack>
        <OpenWanted />
        <WhatsNewOnce />
      </VersionGate>
    </ShellProvider>
  );
}

/** F-62-2: once the catalog has answered, the report link the app was opened with (before the PIN) opens over Home; Back returns Home. An id the catalog does not list gets the report screen's clean "not in your list" line. */
function OpenWanted() {
  const router = useRouter();
  const { catalog } = useShell();
  const settled = catalog.kind !== "loading";
  useEffect(() => {
    if (!settled) return;
    const path = takeWanted();
    if (path) router.push(path as never);
  }, [settled, router]);
  return null;
}

/** D-43 (REQ-390): a different major guide or pipeline → "Naya app chahiye" and no screen of the shell (no report) opens.
 * While it is asked again the screen stays; any other /version answer (newer minor, none, a line) keeps the app as today. */
function VersionGate({ children }: { children: ReactNode }) {
  const { version, reversion } = useShell();
  // Checked on Home open: until the first /version answer nothing of the shell mounts (so no report is asked); a
  // refused / failed /version keeps the app as today. Phase 82: asked again later (back online) → the screens stay.
  const [seen, setSeen] = useState(false);
  if (version.kind !== "loading" && !seen) setSeen(true);
  if (version.kind === "loading" && !seen) return <View testID="version-wait" style={{ flex: 1 }} />;
  const data = version.kind === "ok" ? version.data : null;
  if (!needsNewApp(data)) return children;
  const detail = (data as { detail?: string } | null)?.detail;
  return <NewAppNeeded detail={typeof detail === "string" ? detail : null} busy={version.kind === "ok" && version.busy} onAgain={reversion} />;
}
