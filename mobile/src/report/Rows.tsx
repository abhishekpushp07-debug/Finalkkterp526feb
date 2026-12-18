import { ArrowDownUp, ChevronRight } from "@/src/icons";
import { useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, TextInput, View } from "react-native";

import { show } from "@/src/format";
import { stacked, underKeys } from "@/src/report/above";
import { useDrill, useListed } from "@/src/report/drill";
import type { Column, Row, TableBlock } from "@/src/report/types";
import { font, radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

const MONEY = new Set(["money2", "money"]);

function split(all: Column[]) {
  // D-45: a column another column draws under itself is not drawn on its own
  const under = underKeys(all);
  const columns = all.filter((c) => !under.has(c.key));
  const main = columns.find((c) => c.kind === "text") ?? columns[0];
  const amount = columns.find((c) => MONEY.has(c.kind) && c !== main);
  return { main, amount, rest: columns.filter((c) => c !== main && c !== amount) };
}

const cell = (row: Row, c: Column | undefined) => (c ? show(row[c.key] as never, c.kind) : "");

export const isDated = (t: TableBlock) => t.columns.some((c) => c.kind === "date");

type HeadProps = { table: TableBlock; testID: string; reversed: boolean; onFlip: () => void; q: string; onSearch?: (q: string) => void };

export function TableHead({ table, testID, reversed, onFlip, q, onSearch }: HeadProps) {
  const { colors } = useTheme();
  const [text, setText] = useState(q);
  useEffect(() => {
    if (!onSearch || text === q) return;
    const t = setTimeout(() => onSearch(text.trim()), 450);
    return () => clearTimeout(t);
  }, [text, q, onSearch]);
  return (
    <View style={s.head} testID={testID}>
      <View style={[s.headRow, s.wrap]}>
        <Txt v="card" style={s.grow}>
          {table.title}
        </Txt>
        {table.page?.total !== undefined ? (
          <Txt v="micro" muted testID={`${testID}-total`}>
            {show(table.page.total, "count")}
          </Txt>
        ) : null}
        {isDated(table) ? (
          <Press
            testID={`${testID}-recent-first`}
            slop={6}
            onPress={onFlip}
            style={[s.pill, { backgroundColor: reversed ? colors.bubble : colors.surfaceTertiary, borderColor: reversed ? colors.bubbleRim : colors.rim }]}
          >
            <ArrowDownUp size={13} color={colors.onSurface} />
            <Txt v="caption">Recent First</Txt>
          </Press>
        ) : null}
      </View>
      {onSearch ? (
        <TextInput
          testID={`${testID}-search`}
          value={text}
          onChangeText={setText}
          placeholder="Search"
          placeholderTextColor={colors.muted}
          returnKeyType="search"
          style={[s.search, { color: colors.onSurface, backgroundColor: colors.surfaceTertiary, borderColor: colors.rim, fontFamily: font("Regular") }]}
        />
      ) : null}
    </View>
  );
}

/**
 * F-57-3 → Phase 61 (guide 5.5.1 §6.1, W-44 fixed): a row opens what the phone can open: an entry (`entry` + `path`, the
 * entry screen) or a report the catalog lists (`report` + `params`, e.g. Category Kharch → `wallet-ledger` of that day).
 * A `_open` that is only a website page `path` (the 5.5.0 Category Kharch shape), or a report this phone's catalog does
 * not list, stays a plain row instead of opening an error.
 */
const drillable = (o: Row["_open"], listed: (id: string) => boolean) =>
  o && (("entry" in o && "path" in o) || ("report" in o && listed(o.report))) ? o : null;

export function RowCard({ table, row, testID, total, alt }: { table: TableBlock; row: Row; testID: string; total?: boolean; alt?: boolean }) {
  const { colors } = useTheme();
  const drill = useDrill();
  const listed = useListed();
  const { main, amount, rest } = split(table.columns);
  const open = drillable(row._open, listed);
  const shownRest = rest.filter((c) => (row[c.key] !== undefined && row[c.key] !== "") || (c.above && row[c.above] !== undefined && row[c.above] !== ""));
  const top = main ? stacked(row, main, table.columns) : null;
  return (
    <Press
      testID={testID}
      glow={open ? 16 : undefined}
      flat
      onPress={open ? () => drill(open) : undefined}
      style={[s.row, { backgroundColor: total ? colors.brandTertiary : colors.surfaceSecondary, borderColor: total ? colors.borderStrong : colors.rim }]}
    >
      {alt && !total ? <View pointerEvents="none" style={[StyleSheet.absoluteFill, s.round, { backgroundColor: colors.zebra }]} /> : null}
      <View style={s.headRow}>
        <View style={s.grow}>
          <Txt v="label" style={s.bold} lines={2}>
            {top ? top.top : cell(row, main)}
          </Txt>
          {top?.below ? (
            <Txt v="caption" muted lines={3} testID={`${testID}-below`}>
              {top.below}
            </Txt>
          ) : null}
        </View>
        {amount ? (
          <Txt v="label" style={[s.bold, s.money]} testID={`${testID}-amount`}>
            {cell(row, amount)}
          </Txt>
        ) : null}
        {open ? <ChevronRight size={16} color={colors.muted} /> : null}
      </View>
      {shownRest.length > 0 ? (
        <View style={s.rest}>
          {shownRest.map((c) => (c.above ? <Above key={c.key} row={row} column={c} columns={table.columns} testID={`${testID}-${c.key}`} /> : (
            <Txt key={c.key} v="caption" muted>
              {`${c.label}: ${cell(row, c)}`}
            </Txt>
          )))}
        </View>
      ) : null}
    </Press>
  );
}

/** D-45: an `above` cell in the row's details: label, the value bold, the target column's value small and muted below. */
function Above({ row, column, columns, testID }: { row: Row; column: Column; columns: Column[]; testID: string }) {
  const { top, below } = stacked(row, column, columns);
  return (
    <View style={s.above} testID={testID}>
      <Txt v="caption" muted>
        {`${column.label}: `}
        <Txt v="caption" style={s.bold}>
          {top}
        </Txt>
      </Txt>
      {below ? (
        <Txt v="caption" muted lines={3} testID={`${testID}-below`}>
          {below}
        </Txt>
      ) : null}
    </View>
  );
}

type FootProps = { table: TableBlock; testID: string; paging: { line: string | null } | null; onMore: () => void };

export function TableFoot({ table, testID, paging, onMore }: FootProps) {
  const { colors } = useTheme();
  return (
    <View style={s.foot}>
      {table.note ? (
        <Txt v="caption" muted>
          {table.note}
        </Txt>
      ) : null}
      {paging?.line ? (
        <Txt v="small" testID={`${testID}-more-error`}>
          {paging.line}
        </Txt>
      ) : null}
      {paging && paging.line === null ? <ActivityIndicator color={colors.teal} /> : null}
      {table.page?.more && !(paging && paging.line === null) ? (
        <Press testID={`${testID}-show-more`} onPress={onMore} style={[s.more, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
          <Txt v="label">{paging?.line ? "Try again" : "Show more"}</Txt>
        </Press>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  head: { gap: space.sm, marginTop: space.sm },
  headRow: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  wrap: { flexWrap: "wrap" },
  bold: { fontFamily: font("SemiBold") },
  pill: { height: 30, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: 6 },
  search: { height: 44, borderRadius: radius.pill, borderWidth: 1, paddingHorizontal: space.lg, fontSize: 15 },
  row: { minHeight: 44, justifyContent: "center", borderRadius: 16, borderWidth: 1, paddingHorizontal: space.lg, paddingVertical: space.md, gap: 4 },
  round: { borderRadius: 16 },
  money: { textAlign: "right", fontVariant: ["tabular-nums"] },
  above: { flexBasis: "100%", gap: 1 },
  rest: { flexDirection: "row", flexWrap: "wrap", columnGap: space.md, rowGap: 2 },
  foot: { gap: space.sm, alignItems: "flex-start" },
  more: { height: 40, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center" },
});
