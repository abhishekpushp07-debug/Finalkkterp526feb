import { Stack } from "expo-router";
import { View } from "react-native";
import { type ReactNode, useEffect } from "react";

import { call } from "@/src/door";
import { needsNewApp } from "@/src/pipeline";
import { ShellProvider, useShell } from "@/src/shell";
import { NewAppNeeded } from "@/src/ui/NewAppNeeded";

export const unstable_settings = { anchor: "(tabs)" };

const ALIVE_MS = 60_000;

export default function ShellLayout() {
  useEffect(() => {
    const timer = setInterval(() => void call("/alive"), ALIVE_MS);
    return () => clearInterval(timer);
  }, []);
  return (
    <ShellProvider>
      <VersionGate>
        <Stack screenOptions={{ headerShown: false, animation: "slide_from_right" }}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="story/[key]" options={{ presentation: "transparentModal", animation: "fade", contentStyle: { backgroundColor: "transparent" } }} />
        </Stack>
      </VersionGate>
    </ShellProvider>
  );
}

/** D-43 (REQ-390): a different major guide or pipeline → "Naya app chahiye" and no screen of the shell (no report) opens.
 * While it is asked again the screen stays; any other /version answer (newer minor, none, a line) keeps the app as today. */
function VersionGate({ children }: { children: ReactNode }) {
  const { version, reversion } = useShell();
  // Checked on Home open: until the first /version answer nothing of the shell mounts (so no report is asked); a
  // refused / failed /version keeps the app as today.
  if (version.kind === "loading") return <View testID="version-wait" style={{ flex: 1 }} />;
  const data = version.kind === "ok" ? version.data : null;
  if (!needsNewApp(data)) return children;
  const detail = (data as { detail?: string } | null)?.detail;
  return <NewAppNeeded detail={typeof detail === "string" ? detail : null} busy={version.kind === "ok" && version.busy} onAgain={reversion} />;
}
