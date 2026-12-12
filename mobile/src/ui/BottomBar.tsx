import { usePathname, useRouter } from "expo-router";
import { Banknote, House, ListChecks, type LucideIcon, ReceiptText } from "lucide-react-native";
import { useState } from "react";
import { Pressable, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { indian } from "@/src/format";
import { font, space, useTheme } from "@/src/theme";
import { type Frame, SlidingBubble } from "@/src/ui/Bubble";
import { GlassBar, type Target } from "@/src/ui/Glass";
import { PlusBubble } from "@/src/ui/PlusBubble";
import { Txt } from "@/src/ui/Txt";

type Tab = { key: "home" | "bill" | "payment" | "checking"; label: string; icon: LucideIcon };

const LEFT: Tab[] = [
  { key: "home", label: "Home", icon: House },
  { key: "bill", label: "Bill", icon: ReceiptText },
];
const RIGHT: Tab[] = [
  { key: "payment", label: "Payment", icon: Banknote },
  { key: "checking", label: "Checking", icon: ListChecks },
];

export const BAR_HEIGHT = 64;

type Props = { badge: number; onPlus: () => void; target: Target };

export function BottomBar({ badge, onPlus, target }: Props) {
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const current = usePathname().slice(1);
  const [frames, setFrames] = useState<Record<string, Frame>>({});

  const tab = ({ key, label, icon: Icon }: Tab) => {
    const on = current === key;
    return (
      <Pressable
        key={key}
        testID={`tab-${key}`}
        accessibilityRole="tab"
        accessibilityState={{ selected: on }}
        accessibilityLabel={label}
        onPress={() => router.navigate(`/${key}`)}
        onLayout={(e) => {
          const { x, width } = e.nativeEvent.layout;
          setFrames((f) => ({ ...f, [key]: { x: x + 4, w: width - 8 } }));
        }}
        style={s.tab}
      >
        <View>
          <Icon size={22} color={on ? colors.onSurface : colors.muted} strokeWidth={on ? 2.2 : 1.8} />
          {key === "checking" && badge > 0 ? (
            <View testID="tab-checking-badge" style={[s.badge, { backgroundColor: colors.rose, borderColor: colors.surface }]}>
              <Txt v="micro" color="#FFFFFF" style={s.badgeText}>
                {indian(badge)}
              </Txt>
            </View>
          ) : null}
        </View>
        <Txt v="caption" color={on ? colors.onSurface : colors.muted} style={{ fontFamily: font(on ? "SemiBold" : "Medium") }}>
          {label}
        </Txt>
      </Pressable>
    );
  };

  const [half, setHalf] = useState({ left: 0, right: 0 });
  const raw = frames[current];
  return (
    <View style={s.wrap} pointerEvents="box-none">
      <GlassBar kind="bar" target={target} style={[s.bar, { paddingBottom: insets.bottom, borderTopColor: colors.rim }]}>
        <View style={s.row}>
          <SlidingBubble frame={raw && { x: raw.x + (RIGHT.some((t) => t.key === current) ? half.right : half.left), w: raw.w }} top={6} height={BAR_HEIGHT - 12} />
          <View style={s.side} onLayout={(e) => setHalf((h) => ({ ...h, left: e.nativeEvent.layout.x }))}>
            {LEFT.map(tab)}
          </View>
          <View style={s.plusSlot} />
          <View style={s.side} onLayout={(e) => setHalf((h) => ({ ...h, right: e.nativeEvent.layout.x }))}>
            {RIGHT.map(tab)}
          </View>
        </View>
      </GlassBar>
      <View style={s.plus} pointerEvents="box-none">
        <PlusBubble onPress={onPlus} />
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { position: "absolute", left: 0, right: 0, bottom: 0 },
  bar: { borderTopWidth: 1 },
  row: { height: BAR_HEIGHT, flexDirection: "row", paddingHorizontal: space.sm },
  side: { flex: 2, flexDirection: "row" },
  plusSlot: { width: 76 },
  tab: { flex: 1, alignItems: "center", justifyContent: "center", gap: 2 },
  badge: { position: "absolute", top: -9, right: -14, minWidth: 18, height: 18, borderRadius: 9, paddingHorizontal: 5, borderWidth: 1.5, alignItems: "center", justifyContent: "center" },
  badgeText: { letterSpacing: 0 },
  plus: { position: "absolute", top: -22, left: 0, right: 0, alignItems: "center" },
});
