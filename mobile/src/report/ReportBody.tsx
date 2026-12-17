import { FlashList, type FlashListRef } from "@shopify/flash-list";
import { type ReactElement, type ReactNode, useMemo, useRef, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";

import { FilterPill } from "@/src/filters/FilterPill";
import { Bars, Columns, Donut } from "@/src/report/Charts";
import { FileButton, Footer, Levels } from "@/src/report/Footer";
import { RowCard, TableFoot, TableHead } from "@/src/report/Rows";
import { Bullets, Facts, Heading, Headline, Note } from "@/src/report/Simple";
import { Tiles } from "@/src/report/Tiles";
import type { Block, Entity, Params, ReportAnswer, Row, TableBlock } from "@/src/report/types";
import { query, type Report, type ReportState } from "@/src/report/useReport";
import { radius, space, useTheme } from "@/src/theme";
import { LiquidTabs } from "@/src/ui/Bubble";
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
  const { state, more, again, q, search } = report;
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
        return <RowCard table={item.table} row={item.row} testID={`total-${item.id}`} total />;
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

  const lastPaged = answer?.blocks.reduce<number | null>((last, b, i) => (b.type === "table" && b.page?.more ? i : last), null) ?? null;

  return (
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
      contentContainerStyle={{ paddingTop: top, paddingBottom: bottom, paddingHorizontal: space.lg }}
      ItemSeparatorComponent={Gap}
    />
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
          {answer?.tagline && !RAW_PERIOD.test(answer.tagline) ? (
            <Txt v="small" muted testID="report-tagline" style={embedded && answer ? s.tagline : undefined}>
              {answer.tagline}
            </Txt>
          ) : null}
        </View>
        {filters.shown ? (
          <View style={embedded && answer ? s.pillOnTitle : undefined}>
            <FilterPill testID="report-filters" count={filters.count} onPress={() => filters.open(state.kind === "line" ? filters.refusedAt : undefined)} />
          </View>
        ) : null}
      </View>
      {answer && answer.applied.filters.length > 0 ? (
        <View style={s.bleed}>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.chips}>
            {answer.applied.filters.map((f) => (
              <Press key={f.key} testID={`report-filter-${f.key}`} slop={{ top: 6, bottom: 6 }} onPress={() => filters.open(f.key)} style={[s.chip, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
                <Txt v="caption">{`${f.label}: ${f.text}`}</Txt>
              </Press>
            ))}
          </ScrollView>
        </View>
      ) : null}
      {state.kind === "loading" ? <Skeleton /> : null}
      {state.kind === "line" ? <Problem testID="report-error" line={state.line} onAgain={state.again ? again : undefined} /> : null}
    </View>
  );
}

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
      <Bone style={[s.bone, s.big]} />
      <View style={s.pair}>
        <Bone style={[s.bone, s.flex]} />
        <Bone style={[s.bone, s.flex]} />
      </View>
      <Bone style={s.bone} />
      <Bone style={s.bone} />
    </View>
  );
}

const s = StyleSheet.create({
  gap: { height: space.sm },
  top: { gap: space.sm },
  // Header rhythm 8 / 4 / 12: 8 above the title, 4 to the period and tagline, 12 below; the pill sits on the title's line.
  topRow: { flexDirection: "row", alignItems: "flex-start", gap: space.sm, paddingTop: space.sm, paddingBottom: space.xs },
  period: { marginTop: space.xs },
  tagline: { marginTop: space.xs },
  pillOnTitle: { marginTop: -5 },
  grow: { flex: 1 },
  bleed: { marginHorizontal: -space.lg },
  chips: { height: 44, alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  chip: { height: 32, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", flexShrink: 0 },
  foot: { gap: space.md, marginTop: space.md },
  bone: { height: 64 },
  big: { height: 104 },
  pair: { flexDirection: "row", gap: space.sm },
  flex: { flex: 1 },
});
