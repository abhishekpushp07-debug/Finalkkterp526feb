import { BlurTargetView } from "expo-blur";
import { Tabs } from "expo-router";
import { type ComponentRef, useCallback, useRef, useState } from "react";
import { StyleSheet, View } from "react-native";

import { useShell } from "@/src/shell";
import { BottomBar } from "@/src/ui/BottomBar";
import { PlusSheet, usePlusAsk } from "@/src/PlusSheet";

export const unstable_settings = { anchor: "home" };

export default function TabsLayout() {
  const target = useRef<ComponentRef<typeof View>>(null);
  const [plus, setPlus] = useState(false);
  const { checking } = useShell();
  usePlusAsk(useCallback(() => setPlus(true), []));
  return (
    <View style={s.root}>
      <BlurTargetView ref={target} style={s.root}>
        <Tabs backBehavior="initialRoute" tabBar={() => null} screenOptions={{ headerShown: false, animation: "fade" }}>
          <Tabs.Screen name="home" />
          <Tabs.Screen name="bill" />
          <Tabs.Screen name="payment" />
          <Tabs.Screen name="checking" />
        </Tabs>
      </BlurTargetView>
      <BottomBar target={target} badge={checking.kind === "ok" ? checking.data.total : 0} onPlus={() => setPlus(true)} />
      {plus ? <PlusSheet target={target} onClose={() => setPlus(false)} /> : null}
    </View>
  );
}

const s = StyleSheet.create({ root: { flex: 1 } });
