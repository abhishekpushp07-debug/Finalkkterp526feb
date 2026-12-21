import { FlashList, type FlashListRef } from "@shopify/flash-list";
import { LinearGradient } from "expo-linear-gradient";
import { useLocalSearchParams } from "expo-router";
import { Stagger, useFirstPaint } from "@/src/motion";
import { ListChecks, Search, X } from "@/src/icons";
import { type ComponentProps, useEffect, useMemo, useRef, useState } from "react";
import { ActivityIndicator, RefreshControl, StyleSheet, TextInput, View } from "react-native";
import { useSharedValue, withSequence, withSpring, withTiming } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { EntryCard } from "@/src/checking/EntryCard";
import { ElasticString } from "@/src/ui/flux/ElasticString";
import { reportIndex } from "@/src/content";
import { FilterPanel } from "@/src/filters/FilterPanel";
import { FilterPill } from "@/src/filters/FilterPill";
import { changedCount } from "@/src/filters/model";
import { call } from "@/src/door";
import type { Params, ReportAnswer } from "@/src/report/types";
import { query } from "@/src/report/useReport";
import { EntrySheet } from "@/src/checking/EntrySheet";
import type { Card, View as Which, Waiting } from "@/src/checking/types";
import { useWaiting } from "@/src/checking/useWaiting";
import { indian } from "@/src/format";
import { useLoad, useShell } from "@/src/shell";
import { font, motion, radius, space, useTheme, gutter } from "@/src/theme";
import { BAR_HEIGHT } from "@/src/ui/BottomBar";
import { LiquidTabs, Segmented } from "@/src/ui/Bubble";
import { Frame, useHeadHeight } from "@/src/ui/Frame";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { Press } from "@/src/ui/Press";
import { Empty } from "@/src/ui/Empty";
import { Problem } from "@/src/ui/Problem";
import { Bone } from "@/src/ui/Shimmer";
import { Txt } from "@/src/ui/Txt";
import { SlowLine } from "@/src/ui/SlowLine";
const VIEWS: { key: Which; label: string; empty: string }[] = [
  { key: "unchecked", label: "All Pending", empty: "No unchecked entries pending verification." },
  { key: "flagged", label: "2nd Opinion", empty: "No entries need 2nd opinion right now." },
];
const BELOW = 52 + 56;
// Page 035 parity rows that checking.waiting reads. `sites` choices come from the Checking report's applied.choices.sites (catalog note);
// a person whose Checking report is refused gets no Sites row.
const PANEL = ["sites", "date_from", "date_to"];
export default function Checking() {
  // D-66: the first 8 lines rise in on the list's first paint only
  const first = useFirstPaint();
  const insets = useSafeAreaInsets();
  const head = useHeadHeight();
  const { colors, scheme } = useTheme();
  const { checking: count, recount, catalog, version } = useShell();
  const [extra, setExtra] = useState<Params>({});
  const spec = catalog.kind === "ok" ? reportIndex(catalog.data).get("checking") : undefined;
  // Asked once per catalog; the panel shows a soft skeleton Sites row until it answers, so it never changes shape under the finger.
  const sitesAsk = useMemo(() => (spec ? call<ReportAnswer>("/reports/checking").then((a) => (a.kind === "ok" ? a.data.applied : null)) : null), [spec]);
  const panelFilters = (spec?.filters ?? []).filter((f) => PANEL.includes(f.key));
  const [view, setView] = useState<Which>("unchecked");
  const { all } = useLocalSearchParams<{ all?: string }>(); // Phase 87 REQ-1403: Home's Checking card opens All Pending
  const [askedAll, setAskedAll] = useState(all);
  if (all !== askedAll) { setAskedAll(all); setView("unchecked"); } // a fresh ask (adjusted while rendering, no effect)
  const [type, setType] = useState("");
  const [text, setText] = useState("");
  const [search, setSearch] = useState("");
  useEffect(() => {
    const t = setTimeout(() => setSearch(text.trim()), 400);
    return () => clearTimeout(t);
  }, [text]);
  const list = useWaiting(view, type, search, query(extra));
  // D-14: each view's own count, read from its own answer (same panel filters); the Home strip keeps its own count.
  const panelAsk = query(extra);
  const [pendingCount, recountPending] = useLoad<Waiting>(`/checking?page=1&limit=1&status=unchecked${panelAsk ? `&${panelAsk}` : ""}`);
  const [secondCount, recountSecond] = useLoad<Waiting>(`/checking?page=1&limit=1&status=flagged${panelAsk ? `&${panelAsk}` : ""}`);
  const counts =
    pendingCount.kind === "ok" && secondCount.kind === "ok" ? `${VIEWS[0].label} ${indian(pendingCount.data.total)} · ${VIEWS[1].label} ${indian(secondCount.data.total)}` : null;
  const listRef = useRef<FlashListRef<Card>>(null);
  useEffect(() => {
    listRef.current?.scrollToOffset({ offset: 0, animated: false });
  }, [view, type]);
  const got = list.got;
  const refused = got?.kind === "line" && !got.again;
  const types = got?.kind === "ok" ? got.data.types : count.kind === "ok" ? count.data.types : [];
  const chips = [{ key: "all", label: "All" }, ...types.map((t) => ({ key: t.key, label: t.name, count: indian(t.count) }))];
  const shown = VIEWS.find((v) => v.key === view) ?? VIEWS[0];
  // Phase 28: the elastic string dips and snaps back with one overshoot when a pull refreshes (draw only).
  const kick = useSharedValue(0);
  const refresh = () => {
    kick.set(withSequence(withTiming(46, { duration: motion.fast }), withSpring(0, motion.snap)));
    list.refresh();
    recount();
    recountPending();
    recountSecond();
  };
  const filter = () =>
    showOverlay(
      <CheckingPanel
        ask={sitesAsk}
        filters={panelFilters}
        params={extra}
        today={version.kind === "ok" ? version.data.server_day : undefined}
        onClose={hideOverlay}
        onApply={async (next) => {
          setExtra(next);
          hideOverlay();
          return null;
        }}
      />,
    );
  const open = (card: Card) => showOverlay(<EntrySheet card={card} onClose={hideOverlay} onDecided={refresh} />);
  const header = (
    <View style={s.header}>
      <View testID="checking-hero" style={[s.hero, { borderColor: colors.rim, boxShadow: `0 10px 26px ${colors.bubbleGlow}` }]}>
        <LinearGradient
          colors={scheme === "light" ? [colors.meshTeal, colors.meshSky] : [colors.surfaceTertiary, colors.surfaceSecondary]}
          start={{ x: 0, y: 0 }}
          end={{ x: 1, y: 1 }}
          style={[StyleSheet.absoluteFill, s.round]}
        />
        <LinearGradient colors={["transparent", colors.bubbleSheenA, colors.bubbleSheenB]} start={{ x: 0.2, y: 0 }} end={{ x: 1, y: 1 }} style={[StyleSheet.absoluteFill, s.round]} />
        <LinearGradient pointerEvents="none" colors={[colors.rimSoft, "transparent"]} end={{ x: 0.5, y: 0.6 }} style={[StyleSheet.absoluteFill, s.round]} />
        <Txt v="small" muted>
          Checking me baaki
        </Txt>
        <Txt v="number" testID="checking-list-total">
          {got?.kind === "ok" ? indian(got.data.total) : " "}
        </Txt>
        <Txt v="label" color={colors.onSurfaceSecondary} testID="checking-view-label">
          {shown.label}
        </Txt>
        {counts ? (
          <Txt v="caption" color={colors.onSurfaceSecondary} testID="checking-counts">
            {counts}
          </Txt>
        ) : null}
      </View>
      <View style={s.searchRow}>
      <View style={[s.search, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
        <Search size={16} color={colors.muted} />
        <TextInput
          testID="checking-search"
          value={text}
          onChangeText={setText}
          placeholder="Search"
          placeholderTextColor={colors.muted}
          returnKeyType="search"
          style={[s.input, { color: colors.onSurface, fontFamily: font("Regular") }]}
        />
        {text ? (
          <Press testID="checking-search-clear" label="Clear" slop={10} onPress={() => setText("")}>
            <X size={16} color={colors.muted} />
          </Press>
        ) : null}
      </View>
      {panelFilters.length > 0 ? <FilterPill testID="checking-filters" count={changedCount(panelFilters, extra)} onPress={filter} /> : null}
      </View>
    </View>
  );

  const rows = got?.kind === "ok" ? got.rows : [];
  return (
    <Frame
      testID="checking"
      title="Checking"
      fixed
      busy={list.busy && got !== null}
      belowHeight={refused ? 0 : BELOW}
      below={
        refused ? undefined : (
          <View>
            <Segmented heavy testPrefix="checking-view" items={VIEWS} value={view} onChange={(k) => setView(k as Which)} />
            <LiquidTabs heavy testPrefix="checking-type" items={chips} value={type || "all"} onChange={(k) => setType(k === "all" ? "" : k)} />
          </View>
        )
      }
    >
      {refused ? (
        <View style={[s.pad, { paddingTop: head + space.md }]}>
          <Problem testID="checking-error" line={got.line} />
        </View>
      ) : (
        <FlashList
          ref={listRef}
          testID="checking-list"
          data={rows}
          keyExtractor={keyOf}
          drawDistance={250} // F-86b: web's default 500 px each side kept ~14 tall cards alive; every scroll event re-lays them all
          maintainVisibleContentPosition={{ disabled: true }} // F-86b: as in ReportBody — no anchor correction pass per scroll (pages only add at the end)
          renderItem={({ item, index }) => {
            const card = <EntryCard card={item} testID={`checking-card-${index}`} onOpen={open} />; // Phase 86: only the first 8 rise in (like All Reports)
            return first && index < 8 ? <Stagger i={index} on={first}>{card}</Stagger> : card;
          }}
          ListHeaderComponent={header}
          ListEmptyComponent={
            got === null ? (
              <View style={s.bones}>
                <SlowLine testID="checking-slow" onAgain={refresh} />
                {[0, 1, 2].map((i) => (
                  <Bone key={i} style={s.bone} />
                ))}
              </View>
            ) : got.kind === "line" ? (
              <Problem testID="checking-error" line={got.line} onAgain={refresh} />
            ) : (
              <Empty testID="checking-empty" art={ListChecks} line={shown.empty} kind="Sab saaf hai — aaram se chai pijiye" />
            )
          }
          ListFooterComponent={
            list.loadingMore ? (
              <ActivityIndicator testID="checking-more-loading" color={colors.teal} style={s.more} />
            ) : list.moreLine ? (
              <View style={s.more}>
                <Problem testID="checking-more-error" line={list.moreLine} onAgain={list.more} />
              </View>
            ) : null
          }
          onEndReached={list.more}
          onEndReachedThreshold={0.5}
          scrollEventThrottle={32} // F-86b: like All Reports — FlashList re-lays its cells per scroll event; 16 ms cost the frames
          keyboardShouldPersistTaps="handled"
          keyboardDismissMode="on-drag"
          refreshControl={<RefreshControl refreshing={false} onRefresh={refresh} progressViewOffset={head + BELOW} tintColor={colors.teal} colors={[colors.teal]} />}
          contentContainerStyle={{ paddingTop: head + BELOW + space.sm, paddingBottom: BAR_HEIGHT + insets.bottom + space.xl, paddingHorizontal: gutter }}
        />
      )}
      <ElasticString pull={kick} top={head + BELOW} />
    </Frame>
  );
}

const keyOf = (c: Card) => `${c.module}:${c.id}`;

type Applied = ReportAnswer["applied"];

/** The Checking filter panel: the Sites row waits (skeleton) for the Checking report's site choices; a refusal drops the row. */
function CheckingPanel({ ask, filters, ...rest }: { ask: Promise<Applied | null> | null } & Omit<ComponentProps<typeof FilterPanel>, "applied" | "waiting">) {
  const [applied, setApplied] = useState<Applied | null | undefined>(undefined);
  useEffect(() => {
    let live = true;
    void (ask ?? Promise.resolve(null)).then((a) => live && setApplied(a));
    return () => {
      live = false;
    };
  }, [ask]);
  const shown = filters.filter((f) => f.key !== "sites" || applied === undefined || (applied?.choices.sites?.length ?? 0) > 0);
  return <FilterPanel {...rest} filters={shown} applied={applied ?? undefined} waiting={applied === undefined ? ["sites"] : []} />;
}

const s = StyleSheet.create({
  pad: { paddingHorizontal: gutter },
  header: { gap: space.md, paddingBottom: space.md },
  hero: { borderRadius: radius.lg, borderWidth: 1, padding: space.lg, gap: 2, overflow: "hidden", minHeight: 112 },
  round: { borderRadius: radius.lg },
  searchRow: { flexDirection: "row", alignItems: "center", gap: space.sm },
  search: { flex: 1, height: 46, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  // minWidth 0: at Body size the input's own width squeezed the search icon to nothing (F-58-7)
  input: { flex: 1, minWidth: 0, height: 46, fontSize: 15, outlineWidth: 0 },
  bones: { gap: space.md },
  bone: { height: 128 },
  more: { marginTop: space.md },
});
