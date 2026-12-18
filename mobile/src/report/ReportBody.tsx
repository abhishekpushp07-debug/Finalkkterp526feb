import { FlashList, type FlashListRef } from "@shopify/flash-list";
import { type ReactElement, type ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withTiming } from "react-native-reanimated";
import { StyleSheet, View } from "react-native";

import { FilterPill } from "@/src/filters/FilterPill";
import { show } from "@/src/format";
import { fadeTiming, useEnter } from "@/src/motion";
import { Bars, Columns, Donut } from "@/src/report/Charts";
import { FileButton, Footer, Levels } from "@/src/report/Footer";
import { RowCard, TableFoot, TableHead } from "@/src/report/Rows";
import { Bullets, Facts, Heading, Headline, Note } from "@/src/report/Simple";
import { Tiles } from "@/src/report/Tiles";
import type { Block, Entity, Params, ReportAnswer, Row, TableBlock } from "@/src/report/types";
import { query, type Report, type ReportState } from "@/src/report/useReport";
import { font, radius, space, useTheme, gutter } from "@/src/theme";
import { LiquidTabs } from "@/src/ui/Bubble";
import { HScroll } from "@/src/ui/HScroll";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { useKeptPlace } from "@/src/ui/keptPlace";
import { Bone } from "@/src/ui/Shimmer";
import { Txt } from "@/src/ui/Txt";
import { SlowLine } from "@/src/ui/SlowLine";

type Drawn = Exclude<Block["type"], "table">;
type Draw<K extends Drawn> = (p: { block: Extract<Block, { type: K }>; testID: string }) => ReactElement | null;

const BLOCKS: { [K in Drawn]: Draw<K> } = {
  heading: Heading,
  headline: Headline,
  tiles: ({ block, testID }) => <Tiles items={block.items} title={block.title} testID={testID} open={block.open} role={block.role} note={block.note} />,
  facts: Facts,
  bullets: Bullets,
  note: Note,
  bars: Bars,
  donut: Donut,
  columns: Columns,
  file: ({ block, testID }) => <FileButton testID={testID} title={block.title} about={block.about} icon="pdf" path={`${block.path}?${query(block.params ?? {})}`} />,
};

const known = (b: Block): b is Extract<Block, { type: Drawn }> => b.type in BLOCKS;

type Item =
  | { t: "top"; id: string }
  | { t: "block"; id: string; block: Extract<Block, { type: Drawn }> }
  | { t: "thead"; id: string; table: TableBlock; at: number | null }
  | { t: "row"; id: string; table: TableBlock; row: Row; alt: boolean }
  | { t: "total"; id: string; table: TableBlock; row: Row }
  | { t: "tfoot"; id: string; table: TableBlock; at: number | null }
  | { t: "entities"; id: string }
  | { t: "foot"; id: string };

function flatten(blocks: Block[], prefix: string, pageable: boolean, flipped: Set<string>): Item[] {
  return blocks.flatMap((b, i): Item[] => {
    const id = `${prefix}-${i}`;
    if (b.type === "table") {
      const rows = flipped.has(id) ? [...b.rows].reverse() : b.rows;
      return [
        { t: "thead", id, table: b, at: pageable ? i : null },
        ...rows.map((row, r): Item => ({ t: "row", id: `${id}-r${r}`, table: b, row, alt: r % 2 === 1 })),
        ...(b.total ? [{ t: "total", id: `${id}-total`, table: b, row: b.total } as Item] : []),
        { t: "tfoot", id: `${id}-foot`, table: b, at: pageable ? i : null },
      ];
    }
    return known(b) ? [{ t: "block", id, block: b }] : [];
  });
}

type Props = {
  id: string;
  params: Params;
  depth: number;
  files: string[];
  report: Report;
  header?: ReactNode;
  embedded?: boolean;
  top: number;
  bottom: number;
  filters: Filters;
  /** A book chapter: no files row, no Report check, no level line (the book has its own). */
  bare?: boolean;
};

/** The report's Filters pill: badge count, opener (focus = the row to scroll to) and the row a refusal points at. */
export type Filters = { count: number; shown: boolean; searchable: boolean; open: (focus?: string) => void; refusedAt?: string };

export function ReportBody({ id, params, depth, files, report, header, embedded, top, bottom, filters, bare }: Props) {
  const { colors } = useTheme();
  const { state, more, again, q, search } = report;
  // Phase 59 pocket 9 / 11: the answer replaces the skeleton (same shapes, D-60) with a short fade, not a jump; a new
  // दिखाओ view (a fresh ReportScreen) fades in. Opacity only: nothing waits, taps pass at once.
  const calm = useReducedMotion();
  const shown = useSharedValue(1);
  const was = useRef(state.kind);
  useEffect(() => {
    if (was.current === "loading" && state.kind !== "loading" && !calm) {
      shown.set(0.4);
      shown.set(withTiming(1, fadeTiming));
    }
    was.current = state.kind;
  }, [state.kind, calm, shown]);
  const settle = useAnimatedStyle(() => ({ opacity: shown.value }));
  const enter = useEnter("fade");
  const [flipped, setFlipped] = useState<Set<string>>(new Set());
  const [entity, setEntity] = useState<string | null>(null);
  const answer = state.kind === "ok" ? state.answer : null;
  const entities = answer?.entities ?? [];
  const picked: Entity | undefined = entities.find((e) => e.key === entity) ?? entities[0];

  const items = useMemo<Item[]>(() => {
    if (!answer) return [{ t: "top", id: "top" }];
    return [
      { t: "top", id: "top" },
      ...flatten(answer.blocks, "b", true, flipped),
      ...(entities.length ? [{ t: "entities", id: "entities" } as Item, ...flatten(picked?.blocks ?? [], `e-${picked?.key}`, false, flipped)] : []),
      ...(bare ? [] : [{ t: "foot", id: "foot" } as Item]),
    ];
  }, [answer, entities.length, picked, flipped, bare]);

  const flip = (key: string) =>
    setFlipped((f) => {
      const next = new Set(f);
      if (!next.delete(key)) next.add(key);
      return next;
    });

  const listRef = useRef<FlashListRef<Item>>(null);
  const scrolled = useKeptPlace(listRef);
  const paging = state.kind === "ok" ? state.paging : null;
  const render = ({ item }: { item: Item }) => {
    switch (item.t) {
      case "top":
        return <Top answer={answer} state={state} header={header} embedded={embedded} again={again} filters={filters} />;
      case "block": {
        const Draw = BLOCKS[item.block.type] as Draw<Drawn>;
        return <Draw block={item.block as never} testID={`block-${item.id}`} />;
      }
      case "thead":
        return (
          <TableHead
            table={item.table}
            testID={`table-${item.id}`}
            reversed={flipped.has(item.id)}
            onFlip={() => flip(item.id)}
            q={q}
            onSearch={item.at !== null && item.table.page?.search !== undefined && filters.searchable ? search : undefined}
          />
        );
      case "row":
        return <RowCard table={item.table} row={item.row} alt={item.alt} testID={`row-${item.id}`} />;
      case "total":
        // D-59: the totals row under a top hairline
        return (
          <View style={s.total}>
            <View style={[s.hair, { backgroundColor: colors.borderStrong }]} />
            <RowCard table={item.table} row={item.row} testID={`total-${item.id}`} total />
          </View>
        );
      case "tfoot":
        return <TableFoot table={item.table} testID={`table-${item.id}`} paging={paging && paging.at === item.at ? paging : null} onMore={() => item.at !== null && more(item.at)} />;
      case "entities":
        return <Entities label={answer?.entity_label ?? ""} entities={entities} value={picked?.key ?? ""} onChange={setEntity} picked={picked} />;
      case "foot":
        return (
          <View style={s.foot}>
            {answer ? <Levels levels={answer.levels} depth={depth} /> : null}
            <Footer id={id} params={params} files={files} />
          </View>
        );
    }
  };

  // D-59: the table whose rows are on top keeps its name pinned under the title bar on a frosted pane (draw only).
  const [stuck, setStuck] = useState<TableBlock | null>(null);
  const onViewable = useCallback(({ viewableItems }: { viewableItems: { index: number | null; item: Item }[] }) => {
    const first = viewableItems.filter((v) => v.index !== null).sort((a, b) => (a.index ?? 0) - (b.index ?? 0))[0]?.item;
    setStuck(first && (first.t === "row" || first.t === "total" || first.t === "tfoot") ? first.table : null);
  }, []);
  const lastPaged = answer?.blocks.reduce<number | null>((last, b, i) => (b.type === "table" && b.page?.more ? i : last), null) ?? null;

  return (
    <Animated.View style={[s.fill, settle, enter]}>
    <FlashList
      ref={listRef}
      testID="report-list"
      onScroll={(e) => scrolled(e.nativeEvent.contentOffset.y)}
      scrollEventThrottle={32}
      data={items}
      keyExtractor={(it) => it.id}
      getItemType={(it) => it.t}
      renderItem={render}
      onEndReached={() => lastPaged !== null && !paging && more(lastPaged)}
      onEndReachedThreshold={0.6}
      keyboardShouldPersistTaps="handled"
      contentContainerStyle={{ paddingTop: top, paddingBottom: bottom, paddingHorizontal: gutter }}
      ItemSeparatorComponent={Gap}
      onViewableItemsChanged={onViewable}
      viewabilityConfig={VIEW}
    />
    {stuck ? <Stuck table={stuck} top={top - space.md} /> : null}
    </Animated.View>
  );
}

const VIEW = { itemVisiblePercentThreshold: 10 };

function Stuck({ table, top }: { table: TableBlock; top: number }) {
  const { colors } = useTheme();
  return (
    <View pointerEvents="none" testID="report-sticky-head" style={[s.stuck, { top, backgroundColor: colors.frost, borderBottomColor: colors.borderStrong, backdropFilter: "blur(14px)" } as object]}>
      <Txt v="caption" lines={1} style={[s.grow, s.stuckName]}>
        {table.title}
      </Txt>
      {table.page?.total !== undefined ? (
        <Txt v="micro" muted>
          {show(table.page.total, "count")}
        </Txt>
      ) : null}
    </View>
  );
}

const Gap = () => <View style={s.gap} />;
/** A tagline that is only the raw ISO range ("2026-04-01 → 2026-12-13") repeats applied.period.text, so it is not shown. */
const RAW_PERIOD = /^\s*\d{4}-\d{2}-\d{2}\s*→\s*\d{4}-\d{2}-\d{2}\s*$/;

function Top({ answer, state, header, embedded, again, filters }: { answer: ReportAnswer | null; state: ReportState; header?: ReactNode; embedded?: boolean; again: () => void; filters: Filters }) {
  const { colors } = useTheme();
  return (
    <View style={s.top}>
      {header}
      <View style={s.topRow}>
        <View style={s.grow}>
          {embedded && answer ? (
            <>
              <Txt v="title" testID="report-name">
                {answer.title || answer.report.name}
              </Txt>
              {answer.applied.period ? (
                <Txt v="small" muted testID="report-period" style={s.period}>
                  {answer.applied.period.text}
                </Txt>
              ) : null}
            </>
          ) : null}
          {answer?.tagline && !RAW_PERIOD.test(answer.tagline) ? <About text={answer.tagline} style={embedded && answer ? s.tagline : undefined} /> : null}
        </View>
        {filters.shown ? (
          <View style={embedded && answer ? s.pillOnTitle : undefined}>
            <FilterPill testID="report-filters" count={filters.count} onPress={() => filters.open(state.kind === "line" ? filters.refusedAt : undefined)} />
          </View>
        ) : null}
      </View>
      {answer && answer.applied.filters.length > 0 ? (
        <View style={s.bleed}>
          <HScroll contentContainerStyle={s.chips}>
            {answer.applied.filters.map((f) => (
              <Press key={f.key} testID={`report-filter-${f.key}`} slop={{ top: 6, bottom: 6 }} onPress={() => filters.open(f.key)} style={[s.chip, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
                <Txt v="caption">{`${f.label}: ${f.text}`}</Txt>
              </Press>
            ))}
          </HScroll>
        </View>
      ) : null}
      {state.kind === "loading" ? <Skeleton /> : null}
      {state.kind === "line" ? <Problem testID="report-error" line={state.line} onAgain={state.again ? again : undefined} /> : null}
    </View>
  );
}

/** D-58: the report's about line: Caption, two lines at most; "aur" opens the rest (the same words). Measured as drawn:
 * the line is drawn whole first, and only a text taller than two lines is folded. */
function About({ text, style }: { text: string; style?: object }) {
  const { colors } = useTheme();
  const [long, setLong] = useState(false);
  const [open, setOpen] = useState(false);
  return (
    <View style={style} onLayout={(e) => !long && e.nativeEvent.layout.height > 2 * ABOUT_LINE + 2 && setLong(true)}>
      <Txt v="caption" muted testID="report-tagline" lines={long && !open ? 2 : undefined}>
        {text}
      </Txt>
      {long && !open ? (
        <Press testID="report-tagline-more" label="aur" onPress={() => setOpen(true)} style={s.aur}>
          <Txt v="caption" color={colors.onSurfaceSecondary} style={s.aurText}>
            aur
          </Txt>
        </Press>
      ) : null}
    </View>
  );
}

/** Caption's line height (Txt D-55). */
const ABOUT_LINE = 17;

function Entities({ label, entities, value, onChange, picked }: { label: string; entities: Entity[]; value: string; onChange: (k: string) => void; picked?: Entity }) {
  return (
    <View style={s.top} testID="report-entities">
      {label ? (
        <Txt v="micro" muted>
          {label}
        </Txt>
      ) : null}
      <View style={s.bleed}>
        <LiquidTabs testPrefix="entity" items={entities.map((e) => ({ key: e.key, label: e.title }))} value={value} onChange={onChange} />
      </View>
      {picked?.subtitle || picked?.tag ? (
        <Txt v="small" muted>
          {[picked.subtitle, picked.tag].filter(Boolean).join(" · ")}
        </Txt>
      ) : null}
    </View>
  );
}

export function Skeleton() {
  return (
    <View style={s.top} testID="report-skeleton">
      <SlowLine testID="report-skeleton-slow" />
      {/* D-60: the shapes of what comes: the about line, two rows of tiles, a table's name and its first rows */}
      <Bone style={s.boneLine} />
      <View style={s.pair}>
        <Bone style={[s.boneTile, s.flex]} />
        <Bone style={[s.boneTile, s.flex]} />
      </View>
      <View style={s.pair}>
        <Bone style={[s.boneTile, s.flex]} />
        <Bone style={[s.boneTile, s.flex]} />
      </View>
      <Bone style={s.boneHead} />
      <Bone style={s.boneRow} />
      <Bone style={s.boneRow} />
      <Bone style={s.boneRow} />
    </View>
  );
}

const s = StyleSheet.create({
  fill: { flex: 1 },
  gap: { height: space.sm },
  total: { gap: space.sm },
  hair: { height: StyleSheet.hairlineWidth, marginHorizontal: space.xs },
  stuck: { position: "absolute", left: 0, right: 0, height: 36, flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: gutter, borderBottomWidth: StyleSheet.hairlineWidth },
  stuckName: { fontFamily: font("SemiBold") },
  // "aur" starts right under the folded line; its 44-high tap area hangs below (no overlap with the line at 200 %)
  aur: { minHeight: 44, minWidth: 44, justifyContent: "flex-start", alignSelf: "flex-start", paddingTop: 2, marginBottom: -20 },
  aurText: { fontFamily: font("SemiBold"), textDecorationLine: "underline" },
  top: { gap: space.sm },
  // Header rhythm 8 / 4 / 12: 8 above the title, 4 to the period and tagline, 12 below; the pill sits on the title's line.
  topRow: { flexDirection: "row", alignItems: "flex-start", gap: space.sm, paddingTop: space.sm, paddingBottom: space.xs },
  period: { marginTop: space.xs },
  tagline: { marginTop: space.xs },
  pillOnTitle: { marginTop: -5 },
  grow: { flex: 1 },
  bleed: { marginHorizontal: -gutter },
  chips: { height: 44, alignItems: "center", gap: space.sm, paddingHorizontal: gutter },
  chip: { height: 32, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", flexShrink: 0 },
  foot: { gap: space.md, marginTop: space.md },
  boneLine: { height: 14, width: "70%", borderRadius: 7 },
  boneTile: { height: 84 },
  boneHead: { height: 18, width: "45%", borderRadius: 9, marginTop: space.sm },
  boneRow: { height: 72, borderRadius: 16 },
  pair: { flexDirection: "row", gap: space.sm },
  flex: { flex: 1 },
});
