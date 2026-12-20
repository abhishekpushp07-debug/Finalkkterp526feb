import TableIcon from "lucide-react-native/icons/sheet";
import { useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, TextInput, View } from "react-native";
import type { SharedValue } from "react-native-reanimated";

import { cap } from "@/src/format";
import { Badge } from "@/src/ui/Badge";
import { ArrowDownUp, LayoutList, type LucideIcon } from "@/src/icons"; import { LensSwitch } from "@/src/ui/LensSwitch";
import { Clamp } from "@/src/report/Clamp";
import { GridHead } from "@/src/report/Grid";
import { cardHeads, isDated, linesOf, slotted, wide } from "@/src/report/grid";
import { panelTop } from "@/src/report/segment";
import type { TableBlock } from "@/src/report/types";
import { font, radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** Phase 67: a table's head (name · "N of M lines" · Table view · Recent First · search · column names) and its foot. */
export type Chip = { key: string; label: string; text: string };
type HeadProps = {
  table: TableBlock;
  testID: string;
  reversed: boolean;
  onFlip: () => void;
  q: string;
  onSearch?: (q: string) => void;
  grid: boolean;
  onGrid: () => void;
  x: SharedValue<number>;
  chips: Chip[];
  onChip: (key: string) => void;
};

export function TableHead({ table, testID, q, onSearch, grid, x, chips, onChip, ...pills }: HeadProps) {
  return (
    <View style={s.head} testID={testID}>
      <HeadLine table={table} testID={testID} grid={grid} {...pills} />
      {onSearch ? <Search testID={`${testID}-search`} q={q} onSearch={onSearch} /> : null}
      {table.rows.length ? <Columns table={table} grid={grid} x={x} testID={`${testID}-columns`} /> : <Empty table={table} chips={chips} onChip={onChip} testID={`${testID}-empty`} />}
    </View>
  );
}

type LineProps = { table: TableBlock; testID: string; reversed: boolean; onFlip: () => void; grid: boolean; onGrid: () => void };

function HeadLine({ table, testID, reversed, onFlip, grid, onGrid }: LineProps) {
  const lines = linesOf(table);
  const { colors } = useTheme();
  const apart = /total me nahi/i.test(table.title ?? ""); // its own section: a rule above, a badge beside the name
  return (
    <View style={[s.row, s.wrap, apart && { marginTop: space.lg, paddingTop: space.lg, borderTopWidth: 1, borderTopColor: colors.borderStrong }]}>
      {/* Phase 72: a long table name takes the whole line; "N of M lines" and the pills go under it (was 3 narrow lines) */}
      <Txt v={(table.title?.length ?? 0) > 40 ? "label" : "card"} style={[s.grow, (table.title?.length ?? 0) > 22 && s.whole]}>{table.title}</Txt>
      {apart ? <Badge testID={`${testID}-not-in-total`} text="total me nahi" /> : null}
      {lines ? (
        <Txt v="caption" muted testID={`${testID}-total`}>
          {lines}
        </Txt>
      ) : null}
      {wide(table) && table.rows.length ? <TableViewPill testID={`${testID}-table-view`} on={grid} onPress={onGrid} /> : null}
      {isDated(table) ? <Pill testID={`${testID}-recent-first`} on={reversed} onPress={onFlip} Icon={ArrowDownUp} text="Recent First" /> : null}
    </View>
  );
}

export const TableViewPill = ({ testID, on, onPress, up }: { testID: string; on: boolean; onPress: () => void; up?: boolean }) => (
  <View style={up ? s.hitUp : s.hit}><LensSwitch small testID={testID} label="Table view" on={on} onChange={onPress} off={{ text: "Cards", Icon: LayoutList }} at={{ text: "Table", Icon: TableIcon }} /></View>
);

function Pill({ testID, on, onPress, Icon, text, up }: { testID: string; on: boolean; onPress: () => void; Icon: LucideIcon; text: string; up?: boolean }) {
  const { colors } = useTheme();
  return (
    <Press testID={testID} label={text} slop={6} onPress={onPress} state={{ selected: on }} style={up ? s.hitUp : s.hit}>
      <View style={[s.pill, { backgroundColor: on ? colors.bubble : colors.surfaceTertiary, borderColor: on ? colors.bubbleRim : colors.rim }]}>
        <Icon size={13} strokeWidth={1.75} color={colors.onSurface} />
        <Txt v="caption">{text}</Txt>
      </View>
    </Press>
  );
}

function Search({ testID, q, onSearch }: { testID: string; q: string; onSearch: (q: string) => void }) {
  const { colors } = useTheme();
  const [text, setText] = useState(q);
  useEffect(() => {
    if (text === q) return;
    const t = setTimeout(() => onSearch(text.trim()), 450);
    return () => clearTimeout(t);
  }, [text, q, onSearch]);
  return (
    <TextInput
      testID={testID}
      value={text}
      onChangeText={setText}
      placeholder="Search"
      placeholderTextColor={colors.muted}
      returnKeyType="search"
      style={[s.search, { color: colors.onSurface, backgroundColor: colors.surfaceTertiary, borderColor: colors.rim, fontFamily: font("Regular") }]}
    />
  );
}

/** REQ-1001: the column names: in cards the title column and the hero column; in Table view every column. */
export function Columns({ table, grid, x, testID, sticky }: { table: TableBlock; grid: boolean; x: SharedValue<number>; testID: string; sticky?: boolean }) {
  const { colors } = useTheme();
  const top = sticky ? null : panelTop(colors);
  if (grid) return <GridHead table={table} x={x} testID={testID} style={top} />;
  const h = cardHeads(table);
  return (
    <View style={[s.row, s.columns, top]} testID={testID}>
      <Txt v="caption" muted lines={1} style={s.grow}>
        {cap(h.left)}
      </Txt>
      {h.right ? (
        <Txt v="caption" muted style={s.money}>
          {cap(h.right)}
        </Txt>
      ) : null}
      {slotted(table) ? <View style={s.slot} /> : null}
    </View>
  );
}

/** REQ-1009: an empty table says the website's own words, else "Is filter me kuch nahi", with the filters that are on. */
function Empty({ table, chips, onChip, testID }: { table: TableBlock; chips: Chip[]; onChip: (key: string) => void; testID: string }) {
  const { colors } = useTheme();
  return (
    <View style={[s.empty, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]} testID={testID}>
      <Txt v="body" muted testID={`${testID}-text`}>
        {table.note || "Is filter me kuch nahi"}
      </Txt>
      {chips.length ? (
        <View style={[s.row, s.wrap]}>
          {chips.map((f) => (
            <Press key={f.key} testID={`${testID}-chip-${f.key}`} slop={{ top: 6, bottom: 6 }} onPress={() => onChip(f.key)} style={[s.chip, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
              <Txt v="caption">{`${f.label}: ${f.text}`}</Txt>
            </Press>
          ))}
        </View>
      ) : null}
    </View>
  );
}

type FootProps = { table: TableBlock; testID: string; paging: { line: string | null } | null; onMore: () => void };

/** REQ-1007: the next website page loads under the last line with a quiet spinner; the lines above do not move. */
export function TableFoot({ table, testID, paging, onMore }: FootProps) {
  const { colors } = useTheme();
  const loading = paging !== null && paging.line === null;
  return (
    <View style={s.foot}>
      {table.note && table.rows.length ? <Clamp v="caption" text={table.note} testID={`${testID}-note`} /> : null}
      {paging?.line ? (
        <Txt v="small" testID={`${testID}-more-error`}>
          {paging.line}
        </Txt>
      ) : null}
      {loading ? <ActivityIndicator testID={`${testID}-loading`} size="small" color={colors.muted} style={s.spin} /> : null}
      {table.page?.more && !loading ? (
        <Press testID={`${testID}-show-more`} onPress={onMore} style={[s.more, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
          <Txt v="label">{paging?.line ? "Try again" : "Show more"}</Txt>
        </Press>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  head: { gap: space.sm, marginTop: space.sm },
  row: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  wrap: { flexWrap: "wrap" },
  whole: { flexBasis: "100%" },
  hit: { height: 44, marginVertical: -7, justifyContent: "center" }, // REQ-1162: a 44 px tap area round the 30 px pill
  hitUp: { height: 44, marginTop: -14, justifyContent: "flex-end" }, // the pinned head: the extra area goes up, never over the lines below
  pill: { height: 30, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: 6 },
  search: { height: 44, borderRadius: radius.pill, borderWidth: 1, paddingHorizontal: space.lg, fontSize: 15 },
  columns: { minHeight: 36, paddingHorizontal: space.lg },
  money: { textAlign: "right" },
  slot: { width: 16 },
  empty: { gap: space.md, padding: space.lg, borderRadius: 16, borderWidth: 1 },
  chip: { height: 32, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center" },
  foot: { gap: space.sm, alignItems: "flex-start" },
  spin: { alignSelf: "center", height: 28 },
  more: { height: 40, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center" },
});
