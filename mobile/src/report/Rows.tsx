import { ArrowDownUp, ChevronRight } from "@/src/icons";
import { useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, TextInput, View } from "react-native";

import { show } from "@/src/format";
import { stacked, underKeys } from "@/src/report/above";
import { useDrill } from "@/src/report/drill";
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
      <View style={s.headRow}>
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
 * F-57-3 (01-PIPELINE §3): a row opens a report (`report`) or an entry (`entry` + `path`). A `_open` with only a website
 * page `path` (Category Kharch: "/roznamcha/ledger/…", 404 on the phone pipeline) is not a phone level: the row stays a
 * plain row instead of opening an error.
 */
const drillable = (o: Row["_open"]) => (o && ("report" in o || ("entry" in o && "path" in o)) ? o : null);

export function RowCard({ table, row, testID, total, alt }: { table: TableBlock; row: Row; testID: string; total?: boolean; alt?: boolean }) {
  const { colors } = useTheme();
  const drill = useDrill();
  const { main, amount, rest } = split(table.columns);
  const open = drillable(row._open);
  const shownRest = rest.filter((c) => (row[c.key] !== undefined && row[c.key] !== "") || (c.above && row[c.above] !== undefined && row[c.above] !== ""));
  const top = main ? stacked(row, main, table.columns) : null;
  return (
    <Press
      testID={testID}
      glow={open ? 16 : undefined}
      onPress={open ? () => drill(open) : undefined}
      style={[s.row, { backgroundColor: total ? colors.brandTertiary : colors.surfaceSecondary, borderColor: total ? colors.borderStrong : colors.rim }]}
    >
      {alt && !total ? <View pointerEvents="none" style={[StyleSheet.absoluteFill, s.round, { backgroundColor: colors.tileSky }]} /> : null}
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
  bold: { fontFamily: font("SemiBold") },
  pill: { height: 30, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: 6 },
  search: { height: 44, borderRadius: radius.pill, borderWidth: 1, paddingHorizontal: space.lg, fontSize: 14 },
  row: { borderRadius: 16, borderWidth: 1, paddingHorizontal: space.lg, paddingVertical: space.md, gap: 4 },
  round: { borderRadius: 16 },
  money: { textAlign: "right", fontVariant: ["tabular-nums"] },
  above: { flexBasis: "100%", gap: 1 },
  rest: { flexDirection: "row", flexWrap: "wrap", columnGap: space.md, rowGap: 2 },
  foot: { gap: space.sm, alignItems: "flex-start" },
  more: { height: 40, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center" },
});
