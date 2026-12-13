import { LinearGradient } from "expo-linear-gradient";
import { type ComponentRef, useEffect, useRef, useState } from "react";
import { type NativeScrollEvent, type NativeSyntheticEvent, Pressable, ScrollView, StyleSheet, View } from "react-native";
import { useReducedMotion } from "react-native-reanimated";

import { day } from "@/src/format";
import { font, space, useTheme } from "@/src/theme";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

const ROW = 40;
const SEEN = 5;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const pad = (n: number) => String(n).padStart(2, "0");

function Wheel({ items, index, onIndex, testID }: { items: string[]; index: number; onIndex: (i: number) => void; testID: string }) {
  const { colors } = useTheme();
  const still = useReducedMotion();
  const ref = useRef<ComponentRef<typeof ScrollView>>(null);
  const settle = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  useEffect(() => {
    ref.current?.scrollTo({ y: index * ROW, animated: false });
  }, [index]);
  useEffect(() => () => clearTimeout(settle.current), []);
  const go = (i: number) => {
    const at = Math.max(0, Math.min(items.length - 1, i));
    ref.current?.scrollTo({ y: at * ROW, animated: !still });
    if (at !== index) onIndex(at);
  };
  const onScroll = (e: NativeSyntheticEvent<NativeScrollEvent>) => {
    const y = e.nativeEvent.contentOffset.y;
    clearTimeout(settle.current);
    settle.current = setTimeout(() => go(Math.round(y / ROW)), 140);
  };
  return (
    <View style={s.wheel} testID={testID}>
      <ScrollView ref={ref} showsVerticalScrollIndicator={false} onScroll={onScroll} scrollEventThrottle={32} contentContainerStyle={s.track}>
        {items.map((label, i) => (
          <Pressable key={label} testID={`${testID}-item-${label}`} onPress={() => go(i)} style={s.row}>
            <Txt v={i === index ? "card" : "label"} color={i === index ? colors.onSurface : colors.muted} style={i === index ? s.on : undefined}>
              {label}
            </Txt>
          </Pressable>
        ))}
      </ScrollView>
    </View>
  );
}

/** Liquid-glass wheel (day · month · year); sends YYYY-MM-DD, shows the Indian date. */
export function WheelDate({ title, value, onDone, onClose, testID }: { title: string; value: string; onDone: (iso: string) => void; onClose: () => void; testID: string }) {
  const { colors, scheme } = useTheme();
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(value);
  const [y, setY] = useState(m ? Number(m[1]) : 2026);
  const [mo, setMo] = useState(m ? Number(m[2]) - 1 : 0);
  const [d, setD] = useState(m ? Number(m[3]) : 1);
  const [years] = useState(() => Array.from({ length: 14 }, (_, i) => (m ? Number(m[1]) : 2026) - 10 + i));
  const days = new Date(y, mo + 1, 0).getDate();
  const dd = Math.min(d, days);
  const iso = `${y}-${pad(mo + 1)}-${pad(dd)}`;
  return (
    <Sheet title={title} onClose={onClose} testID={testID}>
      <View style={s.body}>
        <Txt v="title" testID={`${testID}-shown`} style={s.center}>
          {day(iso)}
        </Txt>
        <View style={[s.glass, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
          <View
            pointerEvents="none"
            style={[s.lens, { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 16px ${colors.bubbleGlow}, 0 3px 10px ${scheme === "dark" ? "rgba(0,0,0,0.35)" : "rgba(15,39,51,0.08)"}` }]}
          >
            <LinearGradient colors={[colors.bubbleSheenA, "transparent", colors.bubbleSheenB]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={[StyleSheet.absoluteFill, s.lensRound]} />
          </View>
          <Wheel testID={`${testID}-day`} items={Array.from({ length: days }, (_, i) => pad(i + 1))} index={dd - 1} onIndex={(i) => setD(i + 1)} />
          <Wheel testID={`${testID}-month`} items={MONTHS} index={mo} onIndex={setMo} />
          <Wheel testID={`${testID}-year`} items={years.map(String)} index={Math.max(0, years.indexOf(y))} onIndex={(i) => setY(years[i])} />
          <LinearGradient pointerEvents="none" colors={[colors.sheet, "transparent"]} style={[s.fade, s.top]} />
          <LinearGradient pointerEvents="none" colors={["transparent", colors.sheet]} style={[s.fade, s.bottom]} />
        </View>
        <Press testID={`${testID}-done`} onPress={() => onDone(iso)} style={[s.done, { borderColor: colors.rim }]}>
          <LiquidFill round={25} />
          <Txt v="card" color={colors.ink}>
            Done
          </Txt>
        </Press>
      </View>
    </Sheet>
  );
}

const s = StyleSheet.create({
  body: { paddingHorizontal: space.xl, gap: space.lg },
  center: { textAlign: "center" },
  glass: { height: ROW * SEEN, borderRadius: 24, borderWidth: 1, flexDirection: "row", overflow: "hidden", paddingHorizontal: space.sm },
  lens: { position: "absolute", left: space.sm, right: space.sm, top: ROW * 2, height: ROW, borderRadius: ROW / 2, borderWidth: 1, overflow: "hidden" },
  lensRound: { borderRadius: ROW / 2 },
  wheel: { flex: 1, height: ROW * SEEN },
  track: { paddingVertical: ROW * 2 },
  row: { height: ROW, alignItems: "center", justifyContent: "center" },
  on: { fontFamily: font("Bold") },
  fade: { position: "absolute", left: 0, right: 0, height: ROW * 1.5 },
  top: { top: 0 },
  bottom: { bottom: 0 },
  done: { height: 50, borderRadius: 25, borderWidth: 1, alignItems: "center", justifyContent: "center", overflow: "hidden" },
});
