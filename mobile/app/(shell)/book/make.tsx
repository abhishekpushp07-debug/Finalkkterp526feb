import { LinearGradient } from "expo-linear-gradient";
import { useLocalSearchParams, useRouter } from "expo-router";
import { ArrowDown, ArrowUp, BookOpen, Check, RotateCcw } from "@/src/icons";
import { useEffect, useRef, useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { prepare, stateFilters, toState } from "@/src/books/book";
import { reportIndex } from "@/src/content";
import { call } from "@/src/door";
import { FilterPanel } from "@/src/filters/FilterPanel";
import { FilterPill } from "@/src/filters/FilterPill";
import { changedCount, currentOf, shownFilters } from "@/src/filters/model";
import { day, indian } from "@/src/format";
import type { Chapter, UniversalOptions } from "@/src/pipeline";
import type { Params } from "@/src/report/types";
import { useShell } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { Txt } from "@/src/ui/Txt";

const count = (n: number, one: string, many = `${one}s`) => `${indian(n)} ${n === 1 ? one : many}`;

type Estimate = { pages: number; sites: number; parties: number; items: number; period: { from: string; to: string } };

/** The website's book maker: chapters (on / off, order), the state rows (Phase 4 panel), the estimate, then Prepare (REQ-158..165). */
export default function BookMaker() {
  const { book } = useLocalSearchParams<{ book: string }>();
  const { options, catalog } = useShell();
  if (options.kind !== "ok" || catalog.kind !== "ok") {
    return (
      <Frame testID="book-maker" title="Book" back>
        {options.kind === "line" || options.kind === "refused" ? <Problem testID="book-maker-error" line={options.line} /> : <ActivityIndicator />}
      </Frame>
    );
  }
  return <Maker book={book} options={options.data} filters={stateFilters(reportIndex(catalog.data).get("universal-report")?.filters ?? [])} />;
}

function Maker({ book, options, filters }: { book: string; options: UniversalOptions; filters: ReturnType<typeof stateFilters> }) {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors, scheme } = useTheme();
  const picked = options.books.find((b) => b.key === book);
  const usual = options.chapters.map((c) => c.key);
  const [sections, setSections] = useState<string[]>(() => picked?.sections ?? []);
  const [order, setOrder] = useState<string[]>([]);
  const [params, setParams] = useState<Params>({});
  const [estimate, setEstimate] = useState<Estimate | { line: string } | null>(null);
  const [line, setLine] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [arranging, setArranging] = useState(false);

  const byKey = new Map(options.chapters.map((c) => [c.key, c]));
  const arranged = (order.length ? order : usual).filter((k) => sections.includes(k));
  const state = toState(options.empty_state, filters, params, sections, order.length ? arranged : []);
  const asked = JSON.stringify(state);
  const custom = params.compare === "custom" && !(params.compare_from && params.compare_to);

  // The estimate follows every change of the state (debounced, REQ-162). The opening state is asked at once (Phase 33:
  // the first estimate came 0.5 s late for nothing); only the changes after it wait out the debounce.
  const opened = useRef(false);
  useEffect(() => {
    let live = true;
    // A half-chosen comparison is not asked: the maker shows its own line until both dates are there.
    if (custom) return;
    const wait = opened.current ? 500 : 0;
    opened.current = true;
    const t = setTimeout(() => {
      void call<Estimate>("/universal/estimate", JSON.parse(asked) as object, undefined, 0).then((a) => {
        if (live) setEstimate(a.kind === "ok" ? a.data : { line: a.kind === "line" ? a.line : "" });
      });
    }, wait);
    return () => {
      live = false;
      clearTimeout(t);
    };
  }, [asked, custom]);

  const flip = (key: string) => setSections((all) => (all.includes(key) ? all.filter((k) => k !== key) : [...all, key]));
  const move = (key: string, step: number) => {
    const list = [...arranged];
    const i = list.indexOf(key);
    const j = i + step;
    if (j < 0 || j >= list.length) return;
    [list[i], list[j]] = [list[j], list[i]];
    setOrder([...list, ...usual.filter((k) => !list.includes(k))]);
  };
  const panel = () =>
    showOverlay(
      <FilterPanel
        filters={filters}
        params={params}
        today={options.period.to}
        onClose={hideOverlay}
        onApply={async (next) => {
          if (next.compare === "custom" && !(next.compare_from && next.compare_to)) {
            setParams(next);
            hideOverlay();
            return null;
          }
          // A wrong value is refused by the pipeline with the website's own line, shown inside the panel.
          const a = await call<Estimate>("/universal/estimate", toState(options.empty_state, filters, next, sections, order.length ? arranged : []), undefined, 0);
          if (a.kind === "line") return a.line;
          setParams(next);
          if (a.kind === "ok") setEstimate(a.data);
          hideOverlay();
          return null;
        }}
      />,
    );
  // Double-tap guard (REQ-217): a second tap while the first is still sending does nothing.
  const sending = useRef(false);
  const go = () => {
    if (sending.current) return;
    sending.current = true;
    void goOnce().finally(() => (sending.current = false));
  };
  const goOnce = async () => {
    if (custom || sections.length === 0) return;
    setBusy(true);
    setLine(null);
    const got = await prepare(state, picked?.title ?? "Universal Report");
    setBusy(false);
    if ("id" in got) router.push(`/book/${got.id}`);
    else setLine(got.line);
  };
  const changed = shownFilters(filters).filter((f) => currentOf(f, params) !== currentOf(f, {}));

  return (
    <Frame testID="book-maker" title={picked?.title ?? "Universal Report"} sub={options.company} back bottom={insets.bottom}>
      <GlassCard testID="book-chapters" style={s.card}>
        <View style={s.headRow}>
          <Txt v="card" style={s.grow}>
            Chapters
          </Txt>
          <Txt v="caption" muted testID="book-chapters-count">{`${sections.length} of ${usual.length}`}</Txt>
        </View>
        <View style={s.wrap}>
          {options.chapters.map((c) => (
            <ChapterChip key={c.key} chapter={c} on={sections.includes(c.key)} onPress={() => flip(c.key)} />
          ))}
        </View>
      </GlassCard>

      {arranged.length > 1 ? (
        <GlassCard testID="book-order" style={s.card}>
          <View style={s.headRow}>
            <Press testID="book-order-toggle" slop={{ top: 5, bottom: 5 }} onPress={() => setArranging((a) => !a)} style={s.grow}>
              <Txt v="card">Order</Txt>
              <Txt v="caption" muted lines={1}>
                {arranging ? "Move a chapter earlier or later" : arranged.map((k) => byKey.get(k)?.title ?? k).join(" → ")}
              </Txt>
            </Press>
            {order.length ? (
              <Press testID="book-order-usual" onPress={() => setOrder([])} style={[s.small, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
                <RotateCcw size={13} color={colors.teal} />
                <Txt v="caption">Usual order</Txt>
              </Press>
            ) : null}
          </View>
          {(arranging ? arranged : []).map((k, i) => (
            <View key={k} testID={`book-order-${k}`} style={[s.orderRow, { borderColor: colors.rim, backgroundColor: colors.surfaceTertiary }]}>
              <Txt v="caption" muted style={s.num}>
                {i + 1}
              </Txt>
              <Txt v="label" style={s.grow} lines={1}>
                {byKey.get(k)?.title ?? k}
              </Txt>
              <Press testID={`book-order-${k}-up`} label="Earlier" slop={4} onPress={() => move(k, -1)} style={s.arrow}>
                <ArrowUp size={16} color={i === 0 ? colors.border : colors.onSurface} />
              </Press>
              <Press testID={`book-order-${k}-down`} label="Later" slop={4} onPress={() => move(k, 1)} style={s.arrow}>
                <ArrowDown size={16} color={i === arranged.length - 1 ? colors.border : colors.onSurface} />
              </Press>
            </View>
          ))}
        </GlassCard>
      ) : null}

      <GlassCard testID="book-state" style={s.card}>
        <View style={s.headRow}>
          <Txt v="card" style={s.grow}>
            Filters
          </Txt>
          <FilterPill testID="book-filters" count={changedCount(filters, params)} onPress={panel} />
        </View>
        <Txt v="small" muted testID="book-filters-line">
          {changed.length ? changed.map((f) => f.label).join(" · ") : `${options.period.from} → ${options.period.to} · all sites`}
        </Txt>
        {custom ? (
          <Txt v="small" color={colors.roseInk} testID="book-compare-missing">
            Choose both comparison dates to prepare.
          </Txt>
        ) : null}
      </GlassCard>

      <View testID="book-estimate" style={[s.estimate, { borderColor: colors.bubbleRim, boxShadow: `0 10px 26px ${colors.bubbleGlow}` }]}>
        <LinearGradient colors={scheme === "light" ? [colors.meshTeal, colors.meshSky] : [colors.surfaceTertiary, colors.surfaceSecondary]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={[StyleSheet.absoluteFill, s.round]} />
        {custom ? (
          <Txt v="small" muted>
            Choose both comparison dates to see the pages.
          </Txt>
        ) : estimate && "pages" in estimate ? (
          <>
            <Txt v="number" testID="book-estimate-pages">{`${indian(estimate.pages)} pages`}</Txt>
            <Txt v="label" color={colors.onSurfaceSecondary} testID="book-estimate-line">
              {`${count(estimate.sites, "site")} · ${count(estimate.parties, "party", "parties")} · ${count(estimate.items, "item")} · ${day(estimate.period.from)} to ${day(estimate.period.to)}`}
            </Txt>
          </>
        ) : estimate ? (
          <Txt v="small" testID="book-estimate-error">
            {estimate.line}
          </Txt>
        ) : (
          <ActivityIndicator color={colors.teal} />
        )}
      </View>

      {line ? <Problem testID="book-prepare-error" line={line} onAgain={go} /> : null}
      <Press testID="book-prepare" squish onPress={busy || custom || sections.length === 0 ? undefined : () => void go()} style={[s.prepare, { backgroundColor: colors.border, borderColor: colors.rim }]}>
        {custom || sections.length === 0 ? null : <LiquidFill round={27} />}
        {/* Phase 58 pocket 21: without the fill (not ready yet) the ink is the screen's own text colour (Dark ink on the
            dark ground measured 1.34:1) */}
        {busy ? <ActivityIndicator color={colors.ink} /> : <BookOpen size={18} color={custom || sections.length === 0 ? colors.onSurfaceSecondary : colors.ink} />}
        <Txt v="card" color={custom || sections.length === 0 ? colors.onSurfaceSecondary : colors.ink}>
          Prepare book
        </Txt>
      </Press>
    </Frame>
  );
}

function ChapterChip({ chapter, on, onPress }: { chapter: Chapter; on: boolean; onPress: () => void }) {
  const { colors } = useTheme();
  return (
    <Press
      testID={`book-chapter-${chapter.key}${on ? "-on" : ""}`}
      label={chapter.title}
      state={{ selected: on }}
      slop={{ top: 4, bottom: 4 }}
      onPress={onPress}
      style={[s.chip, on ? { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 14px ${colors.bubbleGlow}` } : { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}
    >
      {on ? <Check size={13} color={colors.teal} /> : null}
      <Txt v="label" color={on ? colors.onSurface : colors.onSurfaceTertiary}>
        {chapter.title}
      </Txt>
    </Press>
  );
}

const s = StyleSheet.create({
  card: { padding: space.lg, gap: space.md },
  headRow: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: space.sm },
  chip: { height: 36, flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1 },
  small: { height: 32, flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1 },
  orderRow: { height: 48, flexDirection: "row", alignItems: "center", gap: space.sm, paddingLeft: space.md, borderRadius: radius.sm, borderWidth: 1 },
  num: { width: 18 },
  arrow: { width: 44, height: 44, alignItems: "center", justifyContent: "center" },
  estimate: { borderRadius: radius.lg, borderWidth: 1, padding: space.xl, gap: space.xs, overflow: "hidden", minHeight: 96, justifyContent: "center" },
  round: { borderRadius: radius.lg },
  prepare: { height: 54, borderRadius: 27, borderWidth: 1, overflow: "hidden", flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm },
});
