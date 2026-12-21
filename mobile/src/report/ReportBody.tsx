import { FlashList, type FlashListRef } from "@shopify/flash-list";
import { type ReactElement, type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSequence, withTiming } from "react-native-reanimated";
import { StyleSheet, View } from "react-native";

import { FilterPill } from "@/src/filters/FilterPill";
import { fadeTiming, useEnter } from "@/src/motion";
import { Bars, Columns, Donut } from "@/src/report/Charts";
import { FileButton } from "@/src/report/Footer";
import { OpenCount } from "@/src/report/OpenCount";
import { GridRow } from "@/src/report/Grid";
import { toggled, useTableView } from "@/src/report/keepToggle";
import { useKeepPlace } from "@/src/report/keepPlace";
import { type Pinned, useTopPin } from "@/src/report/pin";
import { Explain, explainTexts, leadNotes } from "@/src/report/Explain";
import { Entities, ReportFoot } from "@/src/report/ReportParts";
import { Skeleton } from "@/src/report/Skeleton";
import { FilterChips } from "@/src/report/Chips"; import { periodLine } from "@/src/format";
import { Hisse, useJump } from "@/src/report/Hisse";
import { AsOf } from "@/src/report/AsOf";
import { shapeOf } from "@/src/report/shape";
import { shrinkOn } from "@/src/ui/headShrink";
import { usePull } from "@/src/delight/usePull";
import { ElasticString } from "@/src/ui/flux/ElasticString";
import { RowCard } from "@/src/report/Rows";
import { Sticky } from "@/src/report/Sticky";
import { TableFoot, TableHead } from "@/src/report/TableParts";
import { Bullets, Facts, Heading, Headline, Note } from "@/src/report/Simple";
import { Tiles } from "@/src/report/Tiles";
import type { Block, Entity, Params, ReportAnswer, Row, TableBlock } from "@/src/report/types";
import { query, type Report, type ReportState } from "@/src/report/useReport";
import { space, gutter } from "@/src/theme";
import { Problem } from "@/src/ui/Problem";
import { useKeptPlace } from "@/src/ui/keptPlace";
import { Txt } from "@/src/ui/Txt";

export { Skeleton };
export { clearWith } from "@/src/report/clear";
export { rememberShape, shapeOf } from "@/src/report/shape";

type Drawn = Exclude<Block["type"], "table">;
type Draw<K extends Drawn> = (p: { block: Extract<Block, { type: K }>; testID: string; hero?: boolean }) => ReactElement | null;

const BLOCKS: { [K in Drawn]: Draw<K> } = {
  heading: Heading,
  headline: Headline,
  tiles: ({ block, testID, hero }) => <Tiles items={block.items} title={block.title} testID={testID} open={block.open} role={block.role} note={block.note} hero={hero} />,
  facts: Facts,
  bullets: Bullets,
  note: Note,
  bars: Bars,
  donut: Donut,
  columns: Columns,
  file: ({ block, testID }) => <FileButton testID={testID} title={block.title} about={block.about} icon="pdf" path={`${block.path}?${query(block.params ?? {})}`} />,
};

const known = (b: Block): b is Extract<Block, { type: Drawn }> => b.type in BLOCKS;

/** Phase 67: `tb` = the table's key (Table view, sideways offset, sticky head); `last` / `alone` = where the line sits in its panel. */
type Of = { id: string; tb: string; table: TableBlock };
type Item =
  | { t: "top"; id: string }
  | { t: "block"; id: string; block: Extract<Block, { type: Drawn }>; hero?: boolean }
  | ({ t: "thead" | "tfoot"; at: number | null } & Of)
  | ({ t: "row"; row: Row; alt: boolean; last: boolean } & Of)
  | ({ t: "total"; row: Row; alone: boolean } & Of)
  | { t: "entities"; id: string }
  | { t: "foot"; id: string };

function flatten(blocks: Block[], prefix: string, pageable: boolean, flipped: Set<string>, lead?: Set<number>): Item[] {
  const heroAt = prefix === "b" ? blocks.findIndex((b) => b.type === "tiles") : -1; // Phase 76 REQ-1180: the page's hero sits in its first tiles block
  return blocks.flatMap((b, i): Item[] => {
    if (lead?.has(i)) return []; // Phase 68: behind the report's "Yeh report kya batata hai" row
    const id = `${prefix}-${i}`;
    if (b.type === "table") {
      const rows = flipped.has(id) ? [...b.rows].reverse() : b.rows;
      const of = { tb: id, table: b };
      return [
        { t: "thead", id, ...of, at: pageable ? i : null },
        // Phase 78 REQ-1222: a whole table's block.open — every line opens that same report with the open's params
        ...rows.map((row, r): Item => ({ t: "row", id: `${id}-r${r}`, ...of, row: b.open && !row._open ? { ...row, _open: b.open } : row, alt: r % 2 === 1, last: r === rows.length - 1 && !b.total })),
        ...(b.total ? [{ t: "total", id: `${id}-total`, ...of, row: b.total, alone: !rows.length } as Item] : []),
        { t: "tfoot", id: `${id}-foot`, ...of, at: pageable ? i : null },
      ];
    }
    return known(b) ? [{ t: "block", id, block: b, hero: i === heroAt }] : [];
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
export type Filters = { count: number; shown: boolean; searchable: boolean; open: (focus?: string) => void; refusedAt?: string; clear?: (key: string) => (() => void) | null };

export function ReportBody({ id, params, depth, files, report, header, embedded, top, bottom, filters, bare }: Props) {
  const { state, more, again, q, search } = report;
  // Phase 59 p9/11: the answer replaces the skeleton (D-60) and a new दिखाओ view fades in; opacity only, taps pass at once.
  const calm = useReducedMotion();
  const shown = useSharedValue(1);
  const was = useRef(state.kind);
  useEffect(() => {
    if (was.current === "loading" && state.kind !== "loading" && !calm) shown.set(withSequence(withTiming(0.4, { duration: 0 }), withTiming(1, fadeTiming)));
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
      ...flatten(answer.blocks, "b", true, flipped, leadNotes(answer.blocks)),
      ...(entities.length ? [{ t: "entities", id: "entities" } as Item, ...flatten(picked?.blocks ?? [], `e-${picked?.key}`, false, flipped)] : []),
      ...(bare ? [] : [{ t: "foot", id: "foot" } as Item]),
    ];
  }, [answer, entities.length, picked, flipped, bare]);

  const flip = (key: string) => setFlipped((f) => toggled(f, key));
  const listRef = useRef<FlashListRef<Item>>(null);
  // Phase 67 REQ-1005: Table view per table, kept place on switching (the line under the sticky head), one sideways offset each
  const { grid, onGrid, xOf } = useTableView(listRef, top + 3 * space.xl);
  const scrolled = useKeptPlace(listRef, `/report/${id}`);
  const jump = useJump(listRef, items, id, top); // Phase 69: Hisse → heading; a new report opens with the full header
  const paging = state.kind === "ok" ? state.paging : null;
  const pull = usePull(state.kind === "ok" && !!state.busy, again, top); // Phase 81 REQ-1282: pull to refresh = the same re-read as "Dobara"
  const render = ({ item }: { item: Item }) => {
    switch (item.t) {
      case "top":
        return <Top id={id} answer={answer} state={state} header={header} embedded={embedded} again={again} filters={filters} jump={jump} />;
      case "block": {
        const Draw = BLOCKS[item.block.type] as Draw<Drawn>;
        return <Draw block={item.block as never} testID={`block-${item.id}`} hero={item.hero} />;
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
            grid={grid.has(item.tb)}
            onGrid={() => onGrid(item.tb)}
            x={xOf(item.tb)}
            chips={answer?.applied.filters ?? []}
            onChip={filters.open}
          />
        );
      case "row":
      case "total": {
        const total = item.t === "total";
        const last = item.t === "total" || item.last;
        if (grid.has(item.tb)) return <GridRow table={item.table} row={item.row} x={xOf(item.tb)} total={total} alt={item.t === "row" && item.alt} last={last} testID={`grid-${item.id}`} />;
        const seg = item.t === "total" && item.alone ? undefined : last ? "last" : "mid";
        return <RowCard table={item.table} row={item.row} alt={item.t === "row" && item.alt} total={total} seg={seg} testID={`${item.t}-${item.id}`} />;
      }
      case "tfoot":
        return <TableFoot table={item.table} testID={`table-${item.id}`} paging={paging && paging.at === item.at ? paging : null} onMore={() => item.at !== null && more(item.at)} />;
      case "entities":
        return <Entities label={answer?.entity_label ?? ""} entities={entities} value={picked?.key ?? ""} onChange={setEntity} picked={picked} />;
      case "foot":
        return <ReportFoot answer={answer} depth={depth} id={id} params={params} files={files} />;
    }
  };

  // D-59 / Phase 67: the table whose lines are on top is pinned under the title bar (Sticky); only the sticky head redraws.
  const { pin, onViewable } = useTopPin(pinOf);
  const keep = useKeepPlace(listRef, items, top);
  const lastPaged = answer?.blocks.reduce<number | null>((last, b, i) => (b.type === "table" && b.page?.more ? i : last), null) ?? null;

  return (
    <Animated.View style={[s.fill, settle, enter]}>
    <FlashList
      ref={listRef}
      testID="report-list"
      onScroll={(e) => [scrolled, shrinkOn, pull.onY].forEach((f) => f(e.nativeEvent.contentOffset.y))}
      refreshControl={pull.control}
      scrollEventThrottle={32}
      data={items}
      keyExtractor={(it) => it.id}
      getItemType={(it) => ("tb" in it && grid.has(it.tb) && (it.t === "row" || it.t === "total") ? "g" : "") + it.t}
      extraData={grid}
      renderItem={render}
      onEndReached={() => lastPaged !== null && !paging && keep() && more(lastPaged)}
      onEndReachedThreshold={0.6}
      maintainVisibleContentPosition={{ disabled: true }} /* Q-1142: keepPlace.ts puts the place back itself (exact; the built-in one drifted ~1 line) */
      keyboardShouldPersistTaps="handled"
      contentContainerStyle={{ paddingTop: top, paddingBottom: bottom, paddingHorizontal: gutter }}
      ItemSeparatorComponent={Gap}
      onViewableItemsChanged={onViewable}
      viewabilityConfig={VIEW}
    />
    <Sticky pin={pin} top={top - space.md} grid={grid} xOf={xOf} onGrid={onGrid} />
    <ElasticString pull={pull.pull} top={top - space.md} />
    </Animated.View>
  );
}

const VIEW = { itemVisiblePercentThreshold: 10 };
const pinOf = (it: Item): Pinned => (it.t === "row" || it.t === "total" || it.t === "tfoot" ? { table: it.table, tb: it.tb, row: it.t === "row" ? it.row : null } : null);
/** REQ-1004: no gap inside a table's panel (column line → lines → website total). */
const inPanel = (a?: Item, b?: Item) => !!a && !!b && "tb" in a && "tb" in b && a.tb === b.tb && (a.t === "thead" || a.t === "row") && (b.t === "row" || (b.t === "total" && !b.alone));
const Gap = ({ leadingItem, trailingItem }: { leadingItem?: Item; trailingItem?: Item }) => (inPanel(leadingItem, trailingItem) ? null : <View style={s.gap} />);

type TopProps = { id: string; answer: ReportAnswer | null; state: ReportState; header?: ReactNode; embedded?: boolean; again: () => void; filters: Filters; jump: (i: number) => void };

/** Phase 69: header (name, period once) → ⓘ + Filters → one line of chips → Hisse → the website's blocks in its order. */
function Top({ id, answer, state, header, embedded, again, filters, jump }: TopProps) {
  return (
    <View style={s.top}>
      {header}
      <View style={s.topRow}>
        <View style={s.grow}>
          {embedded && answer ? (
            <>
              <Txt v="title" testID="report-name">{answer.title || answer.report.name}</Txt>
              {answer.applied.period ? (
                <Txt v="small" muted testID="report-period" style={s.period}>{periodLine(answer.applied.period)}</Txt>
              ) : null}
            </>
          ) : null}
          {answer ? <Explain texts={explainTexts(answer)} testID="report-about" side={<OpenCount answer={answer} />} /> : null}
        </View>
        {filters.shown ? (
          <View style={embedded && answer ? s.pillOnTitle : undefined}>
            <FilterPill testID="report-filters" count={filters.count} onPress={() => filters.open(state.kind === "line" ? filters.refusedAt : undefined)} />
          </View>
        ) : null}
      </View>
      {answer ? <FilterChips chips={answer.applied.filters} open={filters.open} clear={filters.clear} /> : null}
      <AsOf answer={answer} />
      {answer ? <Hisse blocks={answer.blocks} onJump={jump} /> : null}
      {state.kind === "loading" ? <Skeleton shape={shapeOf(id)} onAgain={again} /> : null}
      {/* REQ-1045: the website's line (else "Thodi der baad dobara kholiye", door.ts) + "Dobara kholiye"; the filters stay */}
      {state.kind === "line" ? <Problem testID="report-error" line={state.line} onAgain={state.again ? again : undefined} again="Dobara kholiye" /> : null}
    </View>
  );
}

const s = StyleSheet.create({
  fill: { flex: 1 },
  gap: { height: space.md },
  top: { gap: space.sm },
  // Header rhythm 8 / 4 / 12: 8 above the title, 4 to the period and tagline, 12 below; the pill sits on the title's line.
  topRow: { flexDirection: "row", alignItems: "flex-start", gap: space.sm, paddingTop: space.sm, paddingBottom: space.xs },
  period: { marginTop: space.xs },
  pillOnTitle: { marginTop: -5 },
  grow: { flex: 1 },
});
