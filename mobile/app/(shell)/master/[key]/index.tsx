import { FlashList } from "@shopify/flash-list";
import { useFocusEffect, useLocalSearchParams, useRouter } from "expo-router";
import { Plus, Search, X } from "@/src/icons";
import { useCallback, useEffect, useRef, useState } from "react";
import { ActivityIndicator, StyleSheet, TextInput, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { FilterPanel } from "@/src/filters/FilterPanel";
import { FilterPill } from "@/src/filters/FilterPill";
import { changedCount } from "@/src/filters/model";
import { type MasterDef, type MastersAnswer, type Row, type RowsAnswer, isOn, listFilters, rowName, rowSub } from "@/src/masters/data";
import { holdRow, takeStale } from "@/src/masters/held";
import { MasterDetail } from "@/src/masters/MasterDetail";
import { call } from "@/src/door";
import { query } from "@/src/report/useReport";
import type { Params } from "@/src/report/types";
import { useLoad, useShell } from "@/src/shell";
import { font, radius, space, useTheme, gutter } from "@/src/theme";
import { Frame, useHeadHeight } from "@/src/ui/Frame";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { Press } from "@/src/ui/Press";
import { Empty } from "@/src/ui/Empty";
import { Problem } from "@/src/ui/Problem";
import { Bone } from "@/src/ui/Shimmer";
import { toast } from "@/src/ui/Toast";
import { Txt } from "@/src/ui/Txt";

const BELOW = 56;
type Got = { rows: Row[]; next: string | null; total: number | null; busy: boolean; line: string | null };

export default function MasterList() {
  const { key } = useLocalSearchParams<{ key: string }>();
  const [masters, again] = useLoad<MastersAnswer>("/masters");
  const def = masters.kind === "ok" ? masters.data.masters.find((m) => m.key === key) : undefined;
  if (!def)
    return (
      <Frame testID="master-list" title="Master" back>
        {masters.kind === "line" || masters.kind === "refused" ? <Problem testID="master-list-error" line={masters.line} onAgain={again} /> : <Bones />}
      </Frame>
    );
  return <List def={def} />;
}

function Bones() {
  return (
    <View style={s.bones}>
      {[0, 1, 2, 3].map((i) => (
        <Bone key={i} style={s.bone} />
      ))}
    </View>
  );
}

/** One master's rows: search `q`, the master's own filters, next pages by `cursor` (REQ-177). */
function List({ def }: { def: MasterDef }) {
  const { version } = useShell();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const head = useHeadHeight();
  const { colors, tone } = useTheme();
  const filters = listFilters(def);
  const [text, setText] = useState("");
  const [word, setWord] = useState("");
  const [params, setParams] = useState<Params>({});
  const [round, setRound] = useState(0);
  const [got, setGot] = useState<Got>({ rows: [], next: null, total: null, busy: true, line: null });
  const [open, setOpen] = useState<Row | null>(null);
  const reopen = useRef<string | null>(null);
  const asking = useRef(false);

  useEffect(() => {
    const t = setTimeout(() => setWord(text.trim()), 350);
    return () => clearTimeout(t);
  }, [text]);
  const ask = (cursor: string | null) => `/masters/${def.key}?${query({ ...params, ...(word ? { q: word } : {}), limit: 50, ...(cursor ? { cursor } : {}) })}`;

  useEffect(() => {
    let live = true;
    setGot((g) => ({ ...g, busy: true, line: null }));
    void call<RowsAnswer>(ask(null)).then((a) => {
      if (!live) return;
      if (a.kind === "ok") {
        setGot({ rows: a.data.rows, next: a.data.next, total: a.data.total, busy: false, line: null });
        // After a 409 the same row opens again with its fresh stamp (REQ-187).
        if (reopen.current) setOpen(a.data.rows.find((r) => r.id === reopen.current) ?? null);
        reopen.current = null;
      }
      else setGot((g) => ({ ...g, busy: false, line: a.kind === "line" ? a.line : null }));
    });
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [def.key, word, params, round]);

  // Back from a save, a 409 or a 404: the list is read again (fresh stamps).
  useFocusEffect(
    useCallback(() => {
      if (!takeStale()) return;
      // The old rows (old stamps) go away at once, so no action can start from a stale stamp while the list is read again.
      setOpen(null);
      setGot((g) => ({ ...g, rows: [], next: null, busy: true }));
      setRound((n) => n + 1);
      // state setters never change: listing them keeps the callback the same one (React Compiler can keep it)
    }, [setOpen, setGot, setRound]),
  );

  const more = () => {
    if (!got.next || asking.current) return;
    asking.current = true;
    void call<RowsAnswer>(ask(got.next)).then((a) => {
      asking.current = false;
      if (a.kind === "ok") setGot((g) => ({ ...g, rows: [...g.rows, ...a.data.rows.filter((r) => !g.rows.some((x) => x.id === r.id))], next: a.data.next }));
    });
  };

  const panel = () =>
    showOverlay(
      <FilterPanel
        filters={filters}
        params={params}
        today={version.kind === "ok" ? version.data.server_day : undefined}
        onClose={hideOverlay}
        onApply={async (next) => {
          setParams(next);
          hideOverlay();
          return null;
        }}
      />,
    );

  const below = (
    <View style={s.below}>
      <View style={[s.search, { backgroundColor: colors.surfaceTertiary, borderColor: colors.borderStrong }]}>
        <Search size={16} color={colors.muted} />
        <TextInput testID="master-search" value={text} onChangeText={setText} placeholder={`Search ${def.name}`} placeholderTextColor={colors.muted} autoCorrect={false} style={[s.input, { color: colors.onSurface, fontFamily: font("Regular") }]} />
        {text ? (
          <Press testID="master-search-clear" label="Clear" slop={8} onPress={() => setText("")}>
            <X size={16} color={colors.muted} />
          </Press>
        ) : null}
      </View>
      {filters.length ? <FilterPill testID="master-filters" count={changedCount(filters, params)} onPress={panel} /> : null}
    </View>
  );

  return (
    <Frame testID="master-list" title={def.name} sub={got.total !== null ? `${got.total} rows · ${def.website_place}` : def.website_place} back fixed below={below} belowHeight={BELOW}>
      <FlashList
        testID="master-rows"
        data={got.rows}
        keyExtractor={(r) => r.id}
        onEndReached={more}
        onEndReachedThreshold={0.6}
        keyboardShouldPersistTaps="handled"
        contentContainerStyle={{ paddingTop: head + BELOW + space.sm, paddingBottom: insets.bottom + 96, paddingHorizontal: gutter }}
        ItemSeparatorComponent={() => <View style={s.sep} />}
        ListHeaderComponent={got.line ? <Problem testID="master-rows-error" line={got.line} onAgain={() => setRound((n) => n + 1)} /> : null}
        ListEmptyComponent={got.busy ? <Bones /> : !got.line ? <Empty testID="master-rows-empty" line="Koi row nahi" /> : null}
        ListFooterComponent={got.next ? <ActivityIndicator color={colors.teal} style={s.foot} /> : null}
        renderItem={({ item }) => (
          <Press testID={`master-row-${item.id}`} onPress={() => setOpen(item)} style={[s.row, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]}>
            <View style={s.grow}>
              <Txt v="label" lines={1}>
                {rowName(item)}
              </Txt>
              {rowSub(item) ? (
                <Txt v="caption" muted lines={1}>
                  {rowSub(item)}
                </Txt>
              ) : null}
            </View>
            <View style={[s.badge, isOn(item) ? { backgroundColor: colors.surfaceTertiary, borderColor: colors.bubbleRim } : { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
              {/* F-35-1: "Chalu" in the deep tone teal (Light 2.37:1 → ≥ 4.5:1 on its pill; Dark keeps #5FD3C6) */}
              <Txt v="caption" color={isOn(item) ? tone.teal : colors.roseInk} testID={`master-row-${item.id}-status`}>
                {isOn(item) ? "Chalu" : "Band"}
              </Txt>
            </View>
          </Press>
        )}
      />
      {def.can.add ? (
        <Press testID="master-add" label={`Naya ${def.name}`} onPress={() => router.push(`/master/${def.key}/form`)} style={[s.fab, { bottom: insets.bottom + space.lg, backgroundColor: colors.brandPrimary, boxShadow: `0 10px 26px ${colors.bubbleGlow}` }]}>
          <Plus size={20} color={colors.onBrandPrimary} />
          <Txt v="label" color={colors.onBrandPrimary} style={s.fabText}>
            Naya jodo
          </Txt>
        </Press>
      ) : null}
      {open ? (
        <MasterDetail
          def={def}
          row={open}
          onClose={() => setOpen(null)}
          onBanks={() => {
            setOpen(null);
            router.push(`/master/party/banks?id=${open.id}&name=${encodeURIComponent(rowName(open))}`);
          }}
          onChange={() => {
            holdRow(open);
            setOpen(null);
            router.push(`/master/${def.key}/form?id=${open.id}`);
          }}
          onStale={(line) => {
            toast(line);
            reopen.current = open.id;
            setOpen(null);
            setGot((g) => ({ ...g, rows: [], next: null, busy: true }));
            setRound((n) => n + 1);
          }}
          onDone={(message) => {
            setOpen(null);
            toast(message);
            // The change gave the row a new stamp: the old rows go until the list is read again.
            setGot((g) => ({ ...g, rows: [], next: null, busy: true }));
            setRound((n) => n + 1);
          }}
        />
      ) : null}
    </Frame>
  );
}

const s = StyleSheet.create({
  fabText: { fontFamily: font("SemiBold") },
  below: { height: BELOW, flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: gutter },
  search: { flex: 1, height: 44, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  input: { flex: 1, minWidth: 0, height: 44, fontSize: 15, outlineWidth: 0, outlineStyle: "none" as never },
  row: { minHeight: 60, paddingHorizontal: space.lg, paddingVertical: space.sm, flexDirection: "row", alignItems: "center", gap: space.md, borderRadius: radius.md, borderWidth: 1 },
  grow: { flex: 1, gap: 2 },
  badge: { height: 24, paddingHorizontal: space.sm, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center" },
  sep: { height: space.sm },
  bones: { gap: space.sm },
  bone: { height: 64 },
  foot: { paddingVertical: space.lg },
  fab: { position: "absolute", right: gutter, height: 52, paddingHorizontal: space.xl, borderRadius: 26, flexDirection: "row", alignItems: "center", gap: space.sm },
});
