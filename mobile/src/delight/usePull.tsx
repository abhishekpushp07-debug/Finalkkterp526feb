import { useEffect, useState } from "react";
import { Platform, RefreshControl } from "react-native";
import { useDerivedValue, useSharedValue, withSpring } from "react-native-reanimated";

import { motion, useTheme } from "@/src/theme";

/**
 * Phase 81 REQ-1282: pull to refresh on a report (as Home has): the same re-read the report's "Dobara" uses (`again`), the
 * elastic string + droplet follow the overscroll, rest bent while the read is out. Native only (the web has no pull).
 */
export function usePull(busy: boolean, again: () => void, top: number) {
  const { colors } = useTheme();
  const y = useSharedValue(0);
  const rest = useSharedValue(0);
  const [pulled, setPulled] = useState(false);
  const [seen, setSeen] = useState(busy);
  if (seen !== busy) {
    setSeen(busy);
    if (!busy) setPulled(false);
  }
  const refreshing = pulled && busy;
  useEffect(() => {
    rest.set(refreshing ? withSpring(46, motion.snap) : 0);
  }, [refreshing, rest]);
  const pull = useDerivedValue(() => Math.max(-y.value, rest.value));
  const start = () => (setPulled(true), again());
  const control = Platform.OS === "web" ? undefined : <RefreshControl refreshing={refreshing} onRefresh={start} progressViewOffset={top} tintColor={colors.teal} colors={[colors.teal, colors.sky]} progressBackgroundColor={colors.surface} />;
  return { pull, control, onY: (v: number) => y.set(v) };
}
