import { useCallback, useEffect, useState } from "react";
import { StyleSheet } from "react-native";
import Animated, { Easing, useAnimatedProps, useReducedMotion, useSharedValue, withTiming } from "react-native-reanimated";
import Svg, { Circle, Defs, LinearGradient, Stop } from "react-native-svg";

import { useTheme } from "@/src/theme";

const Arc = Animated.createAnimatedComponent(Circle);

/** Seconds left on the website's review clock; start(n) restarts it from n. */
export function useCountdown(): [left: number, start: (seconds: number) => void] {
  const [end, setEnd] = useState(0);
  const [now, setNow] = useState(0);
  useEffect(() => {
    if (end <= now) return;
    const t = setTimeout(() => setNow(Date.now()), Math.min(250, end - now));
    return () => clearTimeout(t);
  }, [end, now]);
  const start = useCallback((seconds: number) => {
    const at = Date.now();
    setNow(at);
    setEnd(at + Math.max(0, seconds) * 1000);
  }, []);
  return [Math.max(0, Math.ceil((end - now) / 1000)), start];
}

type Props = { left: number; total: number; size?: number; testID: string };

export function Ring({ left, total, size = 30, testID }: Props) {
  const { colors } = useTheme();
  const still = useReducedMotion();
  const stroke = 3.5;
  const r = (size - stroke) / 2;
  const around = 2 * Math.PI * r;
  const done = total > 0 ? 1 - left / total : 1;
  const p = useSharedValue(done);
  useEffect(() => {
    p.set(still ? done : withTiming(done, { duration: 1000, easing: Easing.linear }));
  }, [done, still, p]);
  const arc = useAnimatedProps(() => ({ strokeDashoffset: around * (1 - p.value) }));
  return (
    <Svg width={size} height={size} testID={testID} style={s.turn}>
      <Defs>
        <LinearGradient id="ring" x1="0" y1="0" x2="1" y2="1">
          <Stop offset="0" stopColor={colors.ringA} />
          <Stop offset="0.65" stopColor={colors.ringB} />
          <Stop offset="1" stopColor={colors.rose} stopOpacity={0.55} />
        </LinearGradient>
      </Defs>
      <Circle cx={size / 2} cy={size / 2} r={r} stroke={colors.ringTrack} strokeWidth={stroke} fill="none" />
      <Arc
        cx={size / 2}
        cy={size / 2}
        r={r}
        stroke="url(#ring)"
        strokeWidth={stroke}
        strokeLinecap="round"
        fill="none"
        strokeDasharray={`${around} ${around}`}
        animatedProps={arc}
      />
    </Svg>
  );
}

const s = StyleSheet.create({ turn: { transform: [{ rotate: "-90deg" }] } });
