import { BlurTargetView } from "expo-blur";
import { Tabs } from "expo-router";
import { type ComponentRef, useCallback, useRef, useState } from "react";
import { StyleSheet, View } from "react-native";
import { useReducedMotion } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { Celebrate } from "@/src/delight/Celebrate";
import { DiyaGlow } from "@/src/delight/DiyaGlow";
import { useShell } from "@/src/shell";
import { BAR_HEIGHT, BottomBar } from "@/src/ui/BottomBar";
import { PlusSheet, usePlusAsk } from "@/src/PlusSheet";

export const unstable_settings = { anchor: "home" };
export default function TabsLayout() {
  const still = useReducedMotion();
  const target = useRef<ComponentRef<typeof View>>(null);
  const insets = useSafeAreaInsets();
  const [plus, setPlus] = useState(false);
  const [shut, setShut] = useState(false);
  const { checking } = useShell();
  usePlusAsk(useCallback(() => setPlus(true), []));
  const closed = useCallback(() => (setPlus(false), setShut(false)), []);
  return (
    <View style={s.root}>
      <BlurTargetView ref={target} style={s.root}>
        {/* Phase 59 D-64 / pocket 8: tab ↔ tab crossfade 140 ms (the router's own animation); reduce-motion → none */}
        <Tabs backBehavior="initialRoute" tabBar={() => null} screenOptions={{ headerShown: false, animation: still ? "none" : "fade", transitionSpec: { animation: "timing", config: { duration: 140 } } }}>
          <Tabs.Screen name="home" />
          <Tabs.Screen name="bill" />
          <Tabs.Screen name="payment" />
          <Tabs.Screen name="checking" />
        </Tabs>
      </BlurTargetView>
      {/* The sheet sits under the bar, so the bubble stays on top and shows × while it is open. */}
      {plus ? <PlusSheet target={target} lift={BAR_HEIGHT + insets.bottom + 30} shut={shut} onClose={closed} /> : null}
      <BottomBar target={target} badge={checking.kind === "ok" ? checking.data.total : 0} open={plus && !shut} onPlus={() => (plus ? setShut(true) : setPlus(true))} />
      <Celebrate />
      <DiyaGlow />
    </View>
  );
}

const s = StyleSheet.create({ root: { flex: 1 } });
