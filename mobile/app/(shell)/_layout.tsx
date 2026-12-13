import { Stack } from "expo-router";
import { useEffect } from "react";

import { call } from "@/src/door";
import { ShellProvider } from "@/src/shell";

export const unstable_settings = { anchor: "(tabs)" };

const ALIVE_MS = 60_000;

export default function ShellLayout() {
  useEffect(() => {
    const timer = setInterval(() => void call("/alive"), ALIVE_MS);
    return () => clearInterval(timer);
  }, []);
  return (
    <ShellProvider>
      <Stack screenOptions={{ headerShown: false, animation: "slide_from_right" }}>
        <Stack.Screen name="(tabs)" />
        <Stack.Screen name="story/[key]" options={{ presentation: "transparentModal", animation: "fade", contentStyle: { backgroundColor: "transparent" } }} />
      </Stack>
    </ShellProvider>
  );
}
