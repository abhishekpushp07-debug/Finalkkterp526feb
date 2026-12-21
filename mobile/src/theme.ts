import { useMemo, useSyncExternalStore } from "react";
import { Dimensions, type ImageStyle, Platform, StyleSheet, type TextStyle, useColorScheme, type ViewStyle } from "react-native";

import { storage } from "@/src/utils/storage";

export type ColorScheme = "light" | "dark";
export type Tone = "navy" | "teal" | "blue" | "green" | "purple" | "rose" | "gold" | "slate";

const light = {
  surface: "#F8FCFF",
  onSurface: "#0F2733",
  surfaceSecondary: "rgba(238,250,250,0.70)",
  onSurfaceSecondary: "#2B4654",
  surfaceTertiary: "rgba(255,255,255,0.74)",
  onSurfaceTertiary: "#4A6372",
  surfaceInverse: "#0F2733",
  onSurfaceInverse: "#F8FCFF",
  muted: "#3F5767",

  brand: "#3BB8AC",
  onBrand: "#FFFFFF",
  brandPrimary: "#0F2733",
  onBrandPrimary: "#FFFFFF",
  brandSecondary: "#5AB4F0",
  onBrandSecondary: "#FFFFFF",
  brandTertiary: "#E6FAF6",
  onBrandTertiary: "#0F2733",

  success: "#15803D",
  onSuccess: "#FFFFFF",
  warning: "#B45309",
  onWarning: "#FFFFFF",
  error: "#C2410C",
  onError: "#FFFFFF",
  info: "#1A64A8",
  onInfo: "#FFFFFF",

  border: "rgba(15,39,51,0.08)",
  borderStrong: "rgba(15,39,51,0.16)",
  divider: "rgba(15,39,51,0.07)",

  meshTeal: "#D3F3EC",
  meshSky: "#D6EBFC",
  meshBlush: "#FCEEF1",
  rim: "rgba(255,255,255,0.92)",
  rimSoft: "rgba(255,255,255,0.55)",
  bar: "rgba(250,253,255,0.74)",
  sheet: "rgba(250,253,255,0.9)",
  scrim: "rgba(15,39,51,0.18)",
  shadow: "#0F2733",
  bubble: "rgba(255,255,255,0.88)",
  bubbleSheenA: "rgba(59,184,172,0.16)",
  bubbleSheenB: "rgba(90,180,240,0.16)",
  bubbleRim: "rgba(240,100,122,0.16)",
  bubbleGlow: "rgba(240,100,122,0.14)",
  teal: "#3BB8AC",
  sky: "#5AB4F0",
  rose: "#F0647A",
  ringA: "#7FDCCF",
  ringB: "#8CCBF5",
  ringC: "rgba(240,100,122,0.35)",
  keyFill: "rgba(255,255,255,0.22)",
  keyRim: "rgba(255,255,255,0.55)",
  keyText: "#FFFFFF",
  headlineEnd: "#173A4A",
  headlineSub: "rgba(248,252,255,0.7)",
  knob: "#FFFFFF",
  roseGlass: "rgba(240,100,122,0.12)",
  roseRim: "rgba(240,100,122,0.32)",
  tileTeal: "rgba(59,184,172,0.07)",
  tileSky: "rgba(90,180,240,0.07)",
  roseInk: "#B23A52",
  amber: "#D9962A",
  amberInk: "#8A5A0B",
  amberGlass: "rgba(232,170,60,0.13)",
  amberRim: "rgba(232,170,60,0.4)",
  ringTrack: "rgba(15,39,51,0.08)",
  track: "rgba(15,39,51,0.055)",
  trackRim: "rgba(15,39,51,0.09)",
  trackShade: "inset 0 1px 3px rgba(15,39,51,0.10)",
  shimmer: "rgba(59,184,172,0.16)",
  ink: "#0F2733",
  wordA: "#0E4A52",
  wordB: "#1F6EA3",
  gapRing: "#FFFFFF",
  gloss: "rgba(255,255,255,0.85)",
  toneBase: "rgba(255,255,255,0.88)",
  glassEdge: "rgba(92,156,168,0.30)", glassLift: "inset 0 1px 0 rgba(255,255,255,1), inset 0 14px 18px -14px rgba(255,255,255,0.95), inset 0 -12px 18px -14px rgba(59,184,172,0.30), 0 1px 2px rgba(15,39,51,0.06), 0 10px 24px -8px rgba(47,150,160,0.30), 0 8px 20px -12px rgba(240,100,122,0.24)",
  glassHero: "inset 0 1px 0 rgba(255,255,255,1), inset 0 14px 18px -14px rgba(255,255,255,0.95), inset 0 -12px 18px -14px rgba(59,184,172,0.30), 0 2px 4px rgba(15,39,51,0.08), 0 18px 36px -12px rgba(47,150,160,0.42), 0 12px 26px -14px rgba(240,100,122,0.34)", glassLine: "inset 0 1px 0 rgba(255,255,255,1), inset 0 -10px 14px -12px rgba(59,184,172,0.26), 0 4px 12px -6px rgba(47,150,160,0.26)", bloom: "rgba(240,100,122,0.13)", glassFoot: "0 14px 24px -12px rgba(47,150,160,0.34), 0 10px 22px -14px rgba(240,100,122,0.22)",
  silkVeil: "rgba(226,246,250,0.50)",
  glassTrack: "rgba(255,255,255,0.32)",
  glassRimHi: "rgba(255,255,255,0.95)",
  glassRimLo: "rgba(15,39,51,0.10)",
  glassInset: "inset 0 2px 5px rgba(15,39,51,0.12), inset 0 -1px 2px rgba(255,255,255,0.7)",
  lensFillA: "rgba(255,255,255,0.78)",
  lensFillB: "rgba(255,255,255,0.18)",
  lensSpec: "rgba(255,255,255,1)",
  lensEdgeA: "rgba(240,120,150,0.35)",
  lensEdgeB: "rgba(80,190,230,0.35)",
  lensShadow: "0 6px 14px rgba(15,39,51,0.16), 0 1px 3px rgba(15,39,51,0.10)",
  paneFill: "rgba(255,255,255,0.55)",
  paneGlow: "rgba(255,255,255,0.9)",
  tintHome: "rgba(59,184,172,0.20)",
  tintBill: "rgba(90,170,240,0.22)",
  tintPayment: "rgba(70,200,150,0.20)",
  tintChecking: "rgba(170,140,230,0.22)",
  // Phase 27 pocket 24: count badge (Checking tab) — deep rose fill, white text, ≥ 4.5:1.
  badge: "#C2185B",
  onBadge: "#FFFFFF",
  zebra: "rgba(15,39,51,0.02)", // Phase 58 D-59: table zebra (2 %)
  // Phase 58 pocket 21: inactive tab / segment labels on glass (muted measured 2.5–3.0:1 there)
  inactive: "#213B47",
  frost: "rgba(248,252,255,0.86)",
};

export type ThemeColors = typeof light;

const dark: ThemeColors = {
  glassEdge: "rgba(255,255,255,0.08)", glassLift: "0 6px 18px rgba(0,0,0,0.35)", glassHero: "0 10px 28px #000000", glassLine: "", bloom: "transparent", glassFoot: "", // D-27 Flux Dark (glass* = before Phase 84)
  surface: "#05060A",
  onSurface: "#EAF4F8",
  surfaceSecondary: "rgba(22,40,62,0.58)",
  onSurfaceSecondary: "#C9DAE3",
  surfaceTertiary: "rgba(30,52,78,0.66)",
  onSurfaceTertiary: "#A9BFCB",
  surfaceInverse: "#EAF4F8",
  onSurfaceInverse: "#071423",
  muted: "#9BB3C1",

  brand: "#5FD3C6",
  onBrand: "#071423",
  brandPrimary: "#EAF4F8",
  onBrandPrimary: "#071423",
  brandSecondary: "#7CC4F5",
  onBrandSecondary: "#071423",
  brandTertiary: "rgba(95,211,198,0.14)",
  onBrandTertiary: "#EAF4F8",

  success: "#4ADE80",
  onSuccess: "#071423",
  warning: "#FBBF24",
  onWarning: "#071423",
  error: "#FB923C",
  onError: "#071423",
  info: "#7CC4F5",
  onInfo: "#071423",

  border: "rgba(255,255,255,0.09)",
  borderStrong: "rgba(255,255,255,0.18)",
  divider: "rgba(255,255,255,0.07)",

  meshTeal: "#0B3036",
  meshSky: "#0C2747",
  meshBlush: "#241427",
  rim: "rgba(255,255,255,0.08)",
  rimSoft: "rgba(255,255,255,0.06)",
  bar: "rgba(8,20,36,0.74)",
  sheet: "rgba(10,24,42,0.92)",
  scrim: "rgba(0,0,0,0.45)",
  shadow: "#000000",
  bubble: "rgba(255,255,255,0.13)",
  bubbleSheenA: "rgba(95,211,198,0.18)",
  bubbleSheenB: "rgba(124,196,245,0.18)",
  bubbleRim: "rgba(255,138,156,0.22)",
  bubbleGlow: "rgba(255,138,156,0.16)",
  teal: "#5FD3C6",
  sky: "#7CC4F5",
  rose: "#FF8A9C",
  ringA: "#5FD3C6",
  ringB: "#7CC4F5",
  ringC: "rgba(255,138,156,0.4)",
  keyFill: "rgba(255,255,255,0.22)",
  keyRim: "rgba(255,255,255,0.55)",
  keyText: "#FFFFFF",
  headlineEnd: "rgba(22,40,62,0.58)",
  headlineSub: "#A9BFCB",
  knob: "#EAF4F8",
  roseGlass: "rgba(255,138,156,0.12)",
  roseRim: "rgba(255,138,156,0.3)",
  tileTeal: "rgba(95,211,198,0.08)",
  tileSky: "rgba(124,196,245,0.08)",
  roseInk: "#FF9DAD",
  amber: "#F2C46B",
  amberInk: "#F2C46B",
  amberGlass: "rgba(242,196,107,0.12)",
  amberRim: "rgba(242,196,107,0.34)",
  ringTrack: "rgba(255,255,255,0.12)",
  track: "rgba(255,255,255,0.05)",
  trackRim: "rgba(255,255,255,0.08)",
  trackShade: "inset 0 1px 3px rgba(0,0,0,0.35)",
  shimmer: "rgba(95,211,198,0.12)",
  ink: "#071423",
  wordA: "#A8EDE4",
  wordB: "#B5DCFA",
  gapRing: "#071423",
  gloss: "rgba(255,255,255,0.2)",
  toneBase: "rgba(255,255,255,0.03)",
  silkVeil: "rgba(4,8,14,0.40)",
  glassTrack: "rgba(255,255,255,0.05)",
  glassRimHi: "rgba(255,236,205,0.55)",
  glassRimLo: "rgba(255,236,205,0.10)",
  glassInset: "inset 0 2px 6px rgba(0,0,0,0.55), inset 0 -1px 1px rgba(255,236,205,0.14)",
  lensFillA: "rgba(255,240,220,0.16)",
  lensFillB: "rgba(0,0,0,0.25)",
  lensSpec: "rgba(255,226,180,0.95)",
  lensEdgeA: "rgba(240,130,160,0.30)",
  lensEdgeB: "rgba(120,200,240,0.25)",
  lensShadow: "0 8px 18px rgba(0,0,0,0.55), 0 1px 3px rgba(0,0,0,0.4)",
  paneFill: "rgba(14,20,30,0.52)",
  paneGlow: "rgba(255,236,205,0.16)",
  tintHome: "rgba(59,184,172,0.22)",
  tintBill: "rgba(90,170,240,0.22)",
  tintPayment: "rgba(70,200,150,0.20)",
  tintChecking: "rgba(200,170,120,0.22)",
  badge: "#C2185B",
  onBadge: "#FFFFFF",
  zebra: "rgba(255,255,255,0.02)",
  inactive: "#9BB3C1",
  frost: "rgba(8,14,24,0.86)",
};

export const tones: Record<ColorScheme, Record<Tone, string>> = {
  light: { navy: "#1E3A5F", teal: "#0A6A61", blue: "#1A64A8", green: "#187243", purple: "#6D4BB3", rose: "#AD304B", gold: "#895E10", slate: "#4A5D6B" },
  dark: { navy: "#9DB8DE", teal: "#5FD3C6", blue: "#7CC4F5", green: "#6EDB9C", purple: "#B9A2F0", rose: "#FF8A9C", gold: "#F2C46B", slate: "#A9BFCB" },
};

export const themes: Record<ColorScheme, ThemeColors> = { light, dark };

/** D-57: the 4-pt spacing scale (4, 8, 12, 16, 20, 24, 32); `section` = the gap between screen sections. */
export const space = { xs: 4, sm: 8, md: 12, lg: 16, xlg: 20, xl: 24, xxl: 32, section: 24 } as const;
/** D-57: every screen's side padding: 16, or 20 on a phone 390 wide or more (read once at start). */
export const gutter: number = Dimensions.get("window").width >= 390 ? space.xlg : space.lg;
export const radius = { sm: 12, md: 18, lg: 24, pill: 999 } as const;
/** Phase 84: a glass face from the tokens (frost, teal hairline sides, white top edge, tinted lift; Dark = the old look). */
export const glassFace = (c: ThemeColors, lift = c.glassLift) => ({ backgroundColor: c.surfaceSecondary, borderColor: c.glassEdge, borderTopColor: c.rim, boxShadow: lift || undefined });
/**
 * Phase 59 D-63: one motion system. spring A (UI) 18 / 220, spring B (sheets) 22 / 180, fades 180 ms ease-out; nothing
 * longer than 280 ms; nothing blocks input. `fast` / `base` / `slow` stay for the older callers (all ≤ 280 ms).
 */
export const motion = {
  fast: 150,
  base: 200,
  slow: 250,
  fade: 180,
  max: 280,
  stagger: 20,
  press: 0.98,
  spring: { damping: 18, stiffness: 220 },
  sheet: { damping: 22, stiffness: 180 },
  snap: { damping: 15, stiffness: 240 },
} as const;
/** D-63 low-end: Android 9–11 (API 28–30) gets the simpler motion (fades only: no morph, stagger, sheen or zoom). */
export const LITE: boolean = Platform.OS === "android" && Number(Platform.Version) < 31;

type Weight = "Regular" | "Medium" | "SemiBold" | "Bold";
export { fontFiles } from "@/src/fontFiles"; // Phase 83: per platform (a phone ships 5 faces, the web 8)
export const font = (w: Weight) => (Platform.OS === "web" ? `NotoSans-${w}, NotoSansDevanagari-${w}` : `NotoSans-${w}`);
export const hindi = (w: Weight) => `NotoSansDevanagari-${w}`;

let chosen: ColorScheme | null = null;
const listeners = new Set<() => void>();
const subscribe = (fn: () => void) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};

export function setColorScheme(scheme: ColorScheme | null) {
  chosen = scheme;
  listeners.forEach((fn) => fn());
}

export async function loadTheme() {
  const kept = await storage.getItem("theme", null);
  if (kept === "light" || kept === "dark") setColorScheme(kept);
}

export function chooseTheme(scheme: ColorScheme) {
  setColorScheme(scheme);
  void storage.setItem("theme", scheme);
}

export function useTheme(): { scheme: ColorScheme; colors: ThemeColors; tone: Record<Tone, string> } {
  const system = useColorScheme();
  const pick = useSyncExternalStore(subscribe, () => chosen, () => chosen);
  const scheme: ColorScheme = pick ?? (system === "dark" ? "dark" : "light");
  return { scheme, colors: themes[scheme], tone: tones[scheme] };
}

type Styles = Record<string, ViewStyle | TextStyle | ImageStyle>;

export function makeStyles<T extends Styles>(factory: (colors: ThemeColors) => T): () => T {
  return function useStyles(): T {
    const { colors } = useTheme();
    return useMemo(() => StyleSheet.create(factory(colors)), [colors]);
  };
}
