import { BlurTargetView } from "expo-blur";
import { useFocusEffect, useRouter } from "expo-router";
import { ChevronLeft } from "lucide-react-native";
import { type ComponentRef, type ReactNode, useCallback, useRef } from "react";
import { RefreshControl, ScrollView, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { hindi, space, useTheme } from "@/src/theme";
import { GlassBar } from "@/src/ui/Glass";
import { Mesh } from "@/src/ui/Mesh";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

export const useHeadHeight = () => useSafeAreaInsets().top + 64;

type Props = { title: string; sub?: string; testID: string; back?: boolean; brand?: boolean; right?: ReactNode; busy?: boolean; fixed?: boolean; below?: ReactNode; belowHeight?: number; tall?: boolean; onRefresh?: () => void; bottom?: number; children: ReactNode };

export function Frame({ title, sub, testID, back, brand, right, busy, fixed, below, belowHeight = 56, tall, onRefresh, bottom = 0, children }: Props) {
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const target = useRef<ComponentRef<typeof View>>(null);
  const head = useHeadHeight() + (tall ? 18 : 0);
  // Back to this screen: the page returns to the spot it was left at (a hidden web screen loses its scroll).
  const scroller = useRef<ComponentRef<typeof ScrollView>>(null);
  const spot = useRef(0);
  const focused = useRef(true);
  const settle = useRef<ReturnType<typeof setTimeout> | null>(null);
  useFocusEffect(
    useCallback(() => {
      const y = spot.current;
      const put = () => y > 0 && scroller.current?.scrollTo({ y, animated: false });
      const timers = [setTimeout(put, 30), setTimeout(put, 200)];
      const ready = setTimeout(() => (focused.current = true), 250);
      return () => {
        focused.current = false;
        [...timers, ready, settle.current].forEach((t) => t && clearTimeout(t));
      };
    }, []),
  );
  return (
    <View style={s.root} testID={testID}>
      <Mesh />
      <BlurTargetView ref={target} style={s.root}>
        {fixed ? (
          <View style={s.root}>{children}</View>
        ) : (
        <ScrollView
          ref={scroller}
          scrollEventThrottle={32}
          onScroll={(e) => {
            // Kept once scrolling settles, so a jump in the instant before leaving (web focus scroll) is not kept.
            const y = e.nativeEvent.contentOffset.y;
            if (settle.current) clearTimeout(settle.current);
            if (focused.current) settle.current = setTimeout(() => (spot.current = y), 250);
          }}
          refreshControl={onRefresh ? <RefreshControl refreshing={false} onRefresh={onRefresh} progressViewOffset={head} tintColor={colors.teal} colors={[colors.teal]} /> : undefined}
          contentContainerStyle={{ paddingTop: head + space.md, paddingBottom: bottom + space.xl, paddingHorizontal: space.lg, gap: space.md }}>
          {children}
        </ScrollView>
        )}
      </BlurTargetView>
      <GlassBar kind="bar" target={target} style={[s.head, { paddingTop: insets.top, height: head + (below ? belowHeight : 0), borderBottomColor: colors.rim }]}>
        <View style={[s.headRow, below ? s.fixedRow : null]}>
          {back && (
            <Press testID="back-button" label="Back" slop={4} onPress={() => router.back()} style={[s.back, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
              <ChevronLeft size={22} color={colors.onSurface} strokeWidth={2.2} />
            </Press>
          )}
          <View style={s.titles}>
            <Txt v="title" lines={1} testID={`${testID}-title`} style={brand ? s.brand : undefined}>
              {title}
            </Txt>
            {sub ? (
              <Txt v="caption" muted lines={tall ? 2 : 1} testID={`${testID}-sub`}>
                {sub}
              </Txt>
            ) : null}
          </View>
          {right}
        </View>
        {below}
        {busy ? <View testID="updating-line" style={[s.busy, { backgroundColor: colors.teal }]} /> : null}
      </GlassBar>
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1 },
  head: { position: "absolute", top: 0, left: 0, right: 0, borderBottomWidth: StyleSheet.hairlineWidth },
  headRow: { flex: 1, flexDirection: "row", alignItems: "center", gap: space.md, paddingHorizontal: space.lg },
  back: { width: 40, height: 40, borderRadius: 20, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  titles: { flex: 1 },
  fixedRow: { flexGrow: 0, flexShrink: 0, flexBasis: "auto", height: 64 },
  brand: { fontFamily: hindi("Bold"), fontSize: 26, lineHeight: 40 },
  busy: { position: "absolute", left: 0, right: 0, bottom: 0, height: 2, opacity: 0.7 },
});
