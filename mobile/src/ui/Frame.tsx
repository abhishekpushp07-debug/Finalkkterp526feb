import MaskedView from "@react-native-masked-view/masked-view";
import { BlurTargetView } from "expo-blur";
import { LinearGradient } from "expo-linear-gradient";
import { useFocusEffect, useRouter } from "expo-router";
import { ChevronLeft } from "@/src/icons";
import { type ComponentRef, type ComponentType, type ReactElement, type ReactNode, useCallback, useEffect, useRef, useState } from "react";
import { Platform, RefreshControl, StyleSheet, type TextStyle, View } from "react-native";
import Animated, { Extrapolation, interpolate, useAnimatedRef, useAnimatedStyle, useDerivedValue, useScrollOffset, useSharedValue, withSpring } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { BRAND } from "@/src/brand";
import { useCalm, useEnter } from "@/src/motion";
import { font, hindi, motion, space, useTheme, gutter } from "@/src/theme";
import { ElasticString } from "@/src/ui/flux/ElasticString";
import { GlassBar } from "@/src/ui/Glass";
import { HeadTitle } from "@/src/ui/HeadTitle";
import { headShrink, SHRINK } from "@/src/ui/headShrink";
import { Silk } from "@/src/ui/glass/Silk";
import { Press } from "@/src/ui/Press";
import { Flying, MorphGhost, type Pending, takeMorph } from "@/src/ui/Morph";
import { Txt } from "@/src/ui/Txt";

/** `compact`: the tab hubs' Instagram-like top bar (title row 52 dp). */
export const useHeadHeight = (compact?: boolean) => useSafeAreaInsets().top + (compact ? 52 : 64);

type Props = { title: string; sub?: string; testID: string; back?: boolean; brand?: boolean; right?: ReactNode; busy?: boolean; fixed?: boolean; below?: ReactNode; belowHeight?: number; tall?: boolean; compact?: boolean; onRefresh?: () => void; bottom?: number; gap?: number; children: ReactNode };

const FOLD = 64;
// The package's class typing predates React 19's JSX types.
const Mask = MaskedView as unknown as ComponentType<{ maskElement: ReactElement; children: ReactNode }>;

/** The brand wordmark (BRAND.name) with a very subtle teal → sky gradient. */
function Wordmark({ title, testID }: { title: string; testID: string }) {
  const { colors } = useTheme();
  if (Platform.OS === "web") {
    const web = { backgroundImage: `linear-gradient(90deg, ${colors.wordA}, ${colors.wordB})`, backgroundClip: "text", WebkitBackgroundClip: "text", color: "transparent" } as unknown as TextStyle;
    return (
      <Txt v="title" lines={1} testID={testID} style={[s.brand, web]}>
        {title}
      </Txt>
    );
  }
  return (
    <Mask
      maskElement={
        <Txt v="title" lines={1} testID={testID} style={s.brand}>
          {title}
        </Txt>
      }
    >
      <LinearGradient colors={[colors.wordA, colors.wordB]} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }}>
        <Txt v="title" lines={1} style={[s.brand, s.hidden]}>
          {title}
        </Txt>
      </LinearGradient>
    </Mask>
  );
}

export function Frame({ title, sub, testID, back, brand, right, busy, fixed, below, belowHeight = 56, tall, compact, onRefresh, bottom = 0, gap = space.md, children }: Props) {
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const target = useRef<ComponentRef<typeof View>>(null);
  const head = useHeadHeight(compact) + (tall ? 18 : 0);
  // Phase 59 D-65: a pushed screen opened from a Home tile / line: the tile's title flies into this title bar.
  const calm = useCalm();
  const [pending] = useState(() => (back && !brand && !calm ? takeMorph() : null));
  const [fly, setFly] = useState<{ src: NonNullable<Pending["box"]>; to: { x: number; y: number; w: number; h: number } } | null>(null);
  const [landed, setLanded] = useState(!pending);
  const enter = useEnter(back ? (pending ? "fade" : "slide") : null);
  const titleBox = useRef<ComponentRef<typeof View>>(null);
  useEffect(() => {
    if (landed) return;
    const t = setTimeout(() => setLanded(true), 700);
    return () => clearTimeout(t);
  }, [landed]);
  // Back to this screen: the page returns to the spot it was left at (a hidden web screen loses its scroll).
  const scroller = useAnimatedRef<Animated.ScrollView>();
  // Home: the header folds into a frosted top bar as the page scrolls (REQ-206); nothing below it moves. Reports: REQ-1048.
  const fold = !!brand && !fixed;
  const offset = useScrollOffset(fold ? scroller : null);
  const small = insets.top + 56;
  const bar = useAnimatedStyle(() => (fold ? { height: interpolate(offset.value, [0, FOLD], [head, small], Extrapolation.CLAMP) } : fixed && back && !below ? { height: head - SHRINK * headShrink.value } : {}));
  // The wordmark shrinks from its left edge: scale about the middle, shifted left by half the width × (1 − scale) (no transformOrigin, F-28c).
  const markW = useSharedValue(0);
  const mark = useAnimatedStyle(() => {
    if (!fold) return {};
    const k = interpolate(offset.value, [0, FOLD], [1, 0.8], Extrapolation.CLAMP);
    return { transform: [{ translateX: -(markW.value / 2) * (1 - k) }, { scale: k }] };
  });
  const fade = useAnimatedStyle(() => (fold ? { opacity: interpolate(offset.value, [0, FOLD * 0.6], [1, 0], Extrapolation.CLAMP), height: interpolate(offset.value, [0, FOLD], [30, 0], Extrapolation.CLAMP) } : fixed && back && !below ? { opacity: 1 - headShrink.value, maxHeight: 30 * (1 - headShrink.value) } : {}));
  // Pull to refresh: the teal spinner stays while the re-read calls are out (REQ-207).
  const [pulled, setPulled] = useState(false);
  const [seen, setSeen] = useState(busy);
  if (seen !== busy) {
    setSeen(busy);
    if (!busy) setPulled(false);
  }
  // Phase 28 elastic string: follows the overscroll (iOS), rests bent while the re-read is out, snaps back; draw only.
  const rest = useSharedValue(0);
  const refreshing = pulled && !!busy;
  useEffect(() => {
    rest.set(refreshing ? withSpring(46, motion.snap) : 0);
  }, [refreshing, rest]);
  const pull = useDerivedValue(() => Math.max(fold ? -offset.value : 0, rest.value));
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
    }, [scroller]),
  );
  return (
    <Animated.View style={[s.root, enter]} testID={testID}>
      <Silk />
      <BlurTargetView ref={target} style={s.root}>
        {fixed ? (
          <View style={s.root}>
            <Flying.Provider value={!landed}>{children}</Flying.Provider>
          </View>
        ) : (
        <Animated.ScrollView
          ref={scroller}
          scrollEventThrottle={32}
          onScroll={(e) => {
            // Kept once scrolling settles, so a jump in the instant before leaving (web focus scroll) is not kept.
            const y = e.nativeEvent.contentOffset.y;
            if (settle.current) clearTimeout(settle.current);
            if (focused.current) settle.current = setTimeout(() => (spot.current = y), 250);
          }}
          refreshControl={
            onRefresh ? (
              <RefreshControl
                refreshing={pulled && !!busy}
                onRefresh={() => {
                  setPulled(true);
                  onRefresh();
                }}
                progressViewOffset={head}
                tintColor={colors.teal}
                colors={[colors.teal, colors.sky]}
                progressBackgroundColor={colors.surface}
              />
            ) : undefined
          }
          contentContainerStyle={{ paddingTop: head + space.md, paddingBottom: bottom + space.xl, paddingHorizontal: gutter, gap }}>
          <Flying.Provider value={!landed}>{children}</Flying.Provider>
        </Animated.ScrollView>
        )}
      </BlurTargetView>
      {onRefresh && !fixed ? <ElasticString pull={pull} top={head} /> : null}
      <Animated.View style={[s.head, { height: head + (below ? belowHeight : 0) }, bar]}>
      <GlassBar kind="bar" target={target} style={[s.fill, { paddingTop: insets.top, borderBottomColor: colors.rim }]}>
        <View pointerEvents="none" style={[s.shine, { top: insets.top }]}>
          <LinearGradient colors={[colors.rimSoft, "transparent"]} style={StyleSheet.absoluteFill} />
        </View>
        <View style={[s.headRow, below ? (compact ? s.compactRow : s.fixedRow) : null]}>
          {back && (
            <Press testID="back-button" label="Back" slop={4} onPress={() => router.back()} style={[s.back, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
              <ChevronLeft size={24} color={colors.onSurface} />
            </Press>
          )}
          <View style={s.titles}>
            {brand ? (
              <Animated.View onLayout={(e) => markW.set(e.nativeEvent.layout.width)} style={[s.markBox, mark]}>
                <Wordmark title={title} testID={`${testID}-title`} />
              </Animated.View>
            ) : (
              <View
                ref={titleBox}
                style={!landed ? s.hidden : undefined}
                onLayout={() =>
                  pending &&
                  !fly &&
                  titleBox.current?.measureInWindow((x, y, w, h) => {
                    // the tile's box may still be measuring: look again for up to ~120 ms, else the plain slide
                    let tries = 0;
                    const look = () => {
                      if (pending.box) setFly({ src: pending.box, to: { x, y, w, h } });
                      else if (tries++ < 8) setTimeout(look, 16);
                      else setLanded(true);
                    };
                    look();
                  })
                }
              >
                <HeadTitle title={title} testID={`${testID}-title`} compact={compact} />
              </View>
            )}
            {sub ? (
              <Animated.View style={[s.subBox, fade]}>
                <Txt v="caption" muted lines={tall ? 2 : 1} fit={!tall} testID={`${testID}-sub`} style={tall ? undefined : s.subSmall}>
                  {tall && sub.includes("\n") ? (
                    <>
                      <Txt v="caption" color={colors.onSurfaceSecondary} style={s.who}>
                        {sub.slice(0, sub.indexOf("\n"))}
                      </Txt>
                      {sub.slice(sub.indexOf("\n"))}
                    </>
                  ) : (
                    sub
                  )}
                </Txt>
              </Animated.View>
            ) : null}
          </View>
          {right}
        </View>
        {below}
        {busy ? <View testID="updating-line" style={[s.busy, { backgroundColor: colors.teal }]} /> : null}
      </GlassBar>
      </Animated.View>
      {fly && !landed ? <MorphGhost src={fly.src} to={fly.to} size={20} onLanded={() => setLanded(true)} /> : null}
    </Animated.View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1 },
  head: { position: "absolute", top: 0, left: 0, right: 0 },
  fill: { flex: 1, borderBottomWidth: StyleSheet.hairlineWidth },
  shine: { position: "absolute", left: 0, right: 0, height: 24 },
  markBox: { alignSelf: "flex-start" },
  subBox: { overflow: "hidden" },
  hidden: { opacity: 0 },
  compactRow: { flexGrow: 0, flexShrink: 0, flexBasis: "auto", height: 52 },
  headRow: { flex: 1, flexDirection: "row", alignItems: "center", gap: space.md, paddingHorizontal: gutter },
  back: { width: 40, height: 40, borderRadius: 20, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  titles: { flex: 1 },
  fixedRow: { flexGrow: 0, flexShrink: 0, flexBasis: "auto", height: 64 },
  // Phase 43: the wordmark's type comes from the brand (Dharm: Devanagari, unchanged).
  brand: { fontFamily: BRAND.wordmark === "latin" ? font("Bold") : hindi("Bold"), fontSize: 28, lineHeight: 40 },
  who: { fontFamily: font("SemiBold") },
  // a screen's sub line under its Title: Micro size (11 / 14) so title + sub stay inside the 64-high bar at 200 %
  subSmall: { fontSize: 11, lineHeight: 14 },
  busy: { position: "absolute", left: 0, right: 0, bottom: 0, height: 2, opacity: 0.7 },
});
