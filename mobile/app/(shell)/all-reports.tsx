import { FlashList, type FlashListRef } from "@shopify/flash-list";
import { useRouter } from "expo-router";
import { useOpenOnce } from "@/src/openOnce";
import { useFirstPaint } from "@/src/motion";
import { CircleCheck, Search, SearchX, X } from "@/src/icons";
import { type ComponentRef, useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from "react";
import { Platform, ScrollView, StyleSheet, TextInput, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { nayeOf, needsOf, reportIndex, viewsOf } from "@/src/content";
import type { Catalog } from "@/src/pipeline";
import { CheckAllSheet } from "@/src/report/CheckAllSheet";
import type { Params } from "@/src/report/types";
import { useShell } from "@/src/shell";
import { font, radius, space, useTheme, gutter } from "@/src/theme";
import { Frame, useHeadHeight } from "@/src/ui/Frame"; import { ReportItem } from "@/src/home/ReportItem";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { Empty } from "@/src/ui/Empty";
import { Press } from "@/src/ui/Press";
import { useKeptPlace } from "@/src/ui/keptPlace";
import { Txt } from "@/src/ui/Txt";

type Group = { key: string; name: string };
type Line = { kind: "line"; key: string; id: string | null; name: string; group: Group; query: Params; needs: string[]; find: string };
type Row = { kind: "head"; key: string; group: Group; at: number; ids: (string | null)[] } | Line;

const BELOW = 52 + 56;

/** Every report the person may open, in the owner's order: the 4 `home` groups, then the `more` groups (REQ-154). */
function lines(catalog: Catalog): Line[] {
  const index = reportIndex(catalog);
  const line = (key: string, id: string | null, name: string, group: Group, query: Params = {}): Line => ({
    kind: "line",
    key,
    id,
    name,
    group,
    query,
    needs: id ? needsOf(index.get(id), query) : [],
    // F-62-2: the catalog's own report name too (a Home line may carry its own wording)
    find: `${name} ${group.name} ${(id && index.get(id)?.name) || ""}`.toLowerCase(),
  });
  const home = catalog.home.flatMap((g) => {
    const group = { key: `home-${g.key}`, name: g.name };
    // D-33: a Home line opens only a report the catalog lists (a book line has no report id)
    return g.reports
      .filter((r) => r.available && (r.report === null || index.has(r.report)))
      .flatMap((r) => [line(`${group.key}-${r.n}`, r.report, `${r.n}. ${r.name}`, group, r.query), ...r.also.map((a, i) => line(`${group.key}-${r.n}-also-${i}`, r.report, a.name, group, a.query))]);
  });
  const more = catalog.more.flatMap((g) => {
    const group = { key: `more-${g.key}`, name: g.name };
    return g.reports.filter((r) => r.available && index.has(r.id)).map((r) => line(`${group.key}-${r.id}`, r.id, r.name, group));
  });
  // D-57c (5.5 §1 / §5): the `naye` groups are All Reports too, after home + more, so search finds the new reports
  // (75 + 30). A report already listed above is not listed twice; today's lines stay as they were.
  const seen = new Set([...home, ...more].map((l) => l.id));
  const naye = (nayeOf(catalog)?.groups ?? []).flatMap((g) => {
    const group = { key: `naye-${g.key}`, name: g.name };
    return g.lines.filter((l) => !seen.has(l.report)).map((l) => ({ ...line(`${group.key}-${l.report}`, l.report, l.name, group), needs: needsOf(l.spec, {}) }));
  });
  // F-62-2: every other report the catalog lets this person open (a Full Report's views too, e.g. Project Overview),
  // by its website name under its catalog group, so search finds it. Never a level (it needs a row's values).
  naye.forEach((l) => seen.add(l.id));
  const rest = catalog.groups.flatMap((g) => {
    const group = { key: `cat-${g.key}`, name: g.name };
    const open = g.reports.filter((r) => r.available && !r.level_of).flatMap((r) => [r, ...viewsOf(r)]);
    return open.filter((r) => !seen.has(r.id) && seen.add(r.id)).map((r) => ({ ...line(`${group.key}-${r.id}`, r.id, r.name, group), needs: needsOf(r, {}) }));
  });
  return [...home, ...more, ...naye, ...rest];
}

/** Local search over the loaded catalog (REQ-155): report and group names, no server call. */
function rows(all: Line[], word: string): Row[] {
  const w = word.trim().toLowerCase();
  const kept = w ? all.filter((l) => l.find.includes(w)) : all;
  const ids = (g: string) => kept.filter((x) => x.group.key === g).map((x) => x.id); // Phase 79: a head card counts its lines
  let at = -1;
  return kept.flatMap((l, i): Row[] => (i === 0 || kept[i - 1].group.key !== l.group.key ? [{ kind: "head", key: `head-${l.group.key}`, group: l.group, at: ++at, ids: ids(l.group.key) }, l] : [l]));
}

export default function AllReports() {
  // D-66: the first 8 lines rise in on the list's first paint only
  const first = useFirstPaint();
  const router = useRouter();
  const push = useOpenOnce();
  const insets = useSafeAreaInsets();
  const head = useHeadHeight();
  const { colors } = useTheme();
  const { catalog } = useShell();
  const [text, setText] = useState("");
  const word = useDeferredValue(text);
  const list = useRef<FlashListRef<Row>>(null);
  const scrolled = useKeptPlace(list, "/all-reports");
  const chipRow = useRef<ComponentRef<typeof ScrollView>>(null);
  const all = useMemo(() => (catalog.kind === "ok" ? lines(catalog.data) : []), [catalog]);
  const data = useMemo(() => rows(all, word), [all, word]);
  const groups = useMemo(() => data.flatMap((r) => (r.kind === "head" ? [r.group] : [])), [data]);

  useEffect(() => {
    chipRow.current?.scrollTo({ x: 0, animated: false });
  }, [word]);
  // The group head lands just under the glass header (search + chips), not behind it.
  const jump = (key: string) => {
    const index = data.findIndex((r) => r.kind === "head" && r.group.key === key);
    if (index >= 0) void list.current?.scrollToIndex({ index, animated: true, viewOffset: -(head + BELOW) });
  };
  const open = useCallback((k: string) => {
    const l = all.find((x) => x.key === k);
    if (l?.id) push({ pathname: "/report/[id]", params: { id: l.id, p: JSON.stringify(l.query) } });
    else if (l) router.navigate("/checking");
  }, [all, push, router]);

  const below = (
    <View style={s.below}>
      <View style={[s.search, { backgroundColor: colors.surfaceTertiary, borderColor: colors.borderStrong }]}>
        <Search size={16} color={colors.muted} />
        <TextInput
          testID="all-reports-search"
          value={text}
          onChangeText={setText}
          placeholder="Search reports"
          placeholderTextColor={colors.muted}
          autoCorrect={false}
          returnKeyType="search"
          style={[s.input, { color: colors.onSurface, fontFamily: font("Regular") }]}
        />
        {text ? (
          <Press testID="all-reports-search-clear" label="Clear" slop={8} onPress={() => setText("")}>
            <X size={16} color={colors.muted} />
          </Press>
        ) : null}
      </View>
      <ScrollView ref={chipRow} horizontal showsHorizontalScrollIndicator={false} style={s.chipRow} contentContainerStyle={s.chips} keyboardShouldPersistTaps="handled">
        {groups.map((g) => (
          <Press key={g.key} testID={`all-reports-chip-${g.key}`} slop={{ top: 4, bottom: 4 }} onPress={() => jump(g.key)} style={[s.chip, { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 10px ${colors.bubbleGlow}` }]}>
            <Txt v="label" lines={1}>
              {g.name}
            </Txt>
          </Press>
        ))}
      </ScrollView>
    </View>
  );

  return (
    <Frame testID="all-reports" title="All reports" back fixed below={below} belowHeight={BELOW}>
      <FlashList
        // A new word = a fresh list from the top (FlashList can trip over in-flight layouts when rows shrink under it).
        key={word.trim().toLowerCase()}
        ref={list}
        testID="all-reports-list"
        onScroll={(e) => scrolled(e.nativeEvent.contentOffset.y)}
        scrollEventThrottle={32}
        data={data}
        keyExtractor={(r) => r.key}
        getItemType={(r) => r.kind}
        // On web a programmatic scroll counts as a drag and would take focus from the search field.
        keyboardDismissMode={Platform.OS === "web" ? "none" : "on-drag"}
        keyboardShouldPersistTaps="handled"
        contentContainerStyle={{ paddingTop: head + BELOW + space.sm, paddingBottom: insets.bottom + space.xl, paddingHorizontal: gutter }}
        ListFooterComponent={
          catalog.kind === "ok" && !word.trim() ? (
            <Press testID="all-reports-check-all" squish onPress={() => showOverlay(<CheckAllSheet onClose={hideOverlay} />)} style={[s.checkAll, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]}>
              <CircleCheck size={16} color={colors.ink} />
              <Txt v="label">Check everything</Txt>
            </Press>
          ) : null
        }
        ListEmptyComponent={
          catalog.kind === "ok" ? (
            // D-42: a person with no report at all gets the calm role line, not the search-miss line
            // D-49: the website's own empty lines (text + fix) replace the app's line when the catalog sends them
            reportIndex(catalog.data).size === 0 ? (
              <Empty testID="all-reports-none" art={SearchX} kind="Thodi der baad dobara dekhiye" line={catalog.data.empty?.text || "Aapke liye abhi koi report nahi"} fix={catalog.data.empty?.text ? catalog.data.empty.fix : null} style={s.empty} />
            ) : (
              <Empty testID="all-reports-empty" art={SearchX} line="Koi report nahi mili" kind="Koi baat nahi — doosra shabd likh kar dekhiye" style={s.empty} />
            )
          ) : null
        }
        renderItem={({ item, index }) => <ReportItem item={item} index={index} first={first} onOpen={open} />}
        ItemSeparatorComponent={() => <View style={s.sep} />}
      />
    </Frame>
  );
}

const s = StyleSheet.create({
  checkAll: { minHeight: 48, marginTop: space.lg, paddingHorizontal: space.lg, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm, borderRadius: 24, borderWidth: 1 },
  below: { height: BELOW },
  search: { height: 44, marginHorizontal: gutter, marginTop: space.xs, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  input: { flex: 1, minWidth: 0, height: 44, fontSize: 15, outlineWidth: 0, outlineStyle: "none" as never },
  chipRow: { height: 56, flexGrow: 0 },
  chips: { height: 56, alignItems: "center", gap: space.sm, paddingHorizontal: gutter },
  chip: { height: 36, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", flexShrink: 0 },
  empty: { marginTop: space.xl },
  sep: { height: space.sm },
});
