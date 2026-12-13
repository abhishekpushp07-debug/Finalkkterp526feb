import { ArrowDownUp, ChevronRight } from "lucide-react-native";
import { useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, TextInput, View } from "react-native";

import { show } from "@/src/format";
import { useDrill } from "@/src/report/drill";
import type { Column, Row, TableBlock } from "@/src/report/types";
import { font, radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

const MONEY = new Set(["money2", "money"]);

function split(columns: Column[]) {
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

export function RowCard({ table, row, testID, total, alt }: { table: TableBlock; row: Row; testID: string; total?: boolean; alt?: boolean }) {
  const { colors } = useTheme();
  const drill = useDrill();
  const { main, amount, rest } = split(table.columns);
  const open = row._open ?? null;
  const shownRest = rest.filter((c) => row[c.key] !== undefined && row[c.key] !== "");
  return (
    <Press
      testID={testID}
      glow={open ? 16 : undefined}
      onPress={open ? () => drill(open) : undefined}
      style={[s.row, { backgroundColor: total ? colors.brandTertiary : colors.surfaceSecondary, borderColor: total ? colors.borderStrong : colors.rim }]}
    >
      {alt && !total ? <View pointerEvents="none" style={[StyleSheet.absoluteFill, s.round, { backgroundColor: colors.tileSky }]} /> : null}
      <View style={s.headRow}>
        <Txt v="label" style={[s.grow, s.bold]} lines={2}>
          {cell(row, main)}
        </Txt>
        {amount ? (
          <Txt v="label" style={[s.bold, s.money]} testID={`${testID}-amount`}>
            {cell(row, amount)}
          </Txt>
        ) : null}
        {open ? <ChevronRight size={16} color={colors.muted} /> : null}
      </View>
      {shownRest.length > 0 ? (
        <View style={s.rest}>
          {shownRest.map((c) => (
            <Txt key={c.key} v="caption" muted>
              {`${c.label}: ${cell(row, c)}`}
            </Txt>
          ))}
        </View>
      ) : null}
    </Press>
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
  rest: { flexDirection: "row", flexWrap: "wrap", columnGap: space.md, rowGap: 2 },
  foot: { gap: space.sm, alignItems: "flex-start" },
  more: { height: 40, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center" },
});
