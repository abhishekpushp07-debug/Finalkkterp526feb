import { useRouter } from "expo-router";
import { BookOpen } from "lucide-react-native";
import { useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";

import { OTHER_BOOKS, reportIndex } from "@/src/content";
import { prepare, useMade } from "@/src/books/book";
import type { Catalog, SavedView, UniversalOptions } from "@/src/pipeline";
import type { Load } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { LiquidTabs } from "@/src/ui/Bubble";
import { GlassCard } from "@/src/ui/Glass";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { Txt } from "@/src/ui/Txt";

function Universal({ options }: { options: UniversalOptions }) {
  const router = useRouter();
  const { colors } = useTheme();
  const made = useMade();
  const [book, setBook] = useState(options.books[0]?.key ?? "");
  const [busy, setBusy] = useState<string | null>(null);
  const [line, setLine] = useState<string | null>(null);
  const titles = new Map(options.chapters.map((c) => [c.key, c.title]));
  const picked = options.books.find((b) => b.key === book);
  // A saved view is prepared with its state exactly as the website saved it (REQ-170).
  const view = async (v: SavedView) => {
    setBusy(v.id);
    setLine(null);
    const got = await prepare(v.state, v.name);
    setBusy(null);
    if ("id" in got) router.push(`/book/${got.id}`);
    else setLine(got.line);
  };
  return (
    <View style={s.gap}>
      <View style={s.bleed}>
        <LiquidTabs testPrefix="books-tab" items={options.books.map((b) => ({ key: b.key, label: b.title }))} value={book} onChange={setBook} />
      </View>
      <View testID="books-chapters" style={s.wrap}>
        {(picked?.sections ?? []).map((key) => (
          <View key={key} testID={`books-chapter-${key}`} style={[s.small, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]}>
            <Txt v="caption">{titles.get(key) ?? key}</Txt>
          </View>
        ))}
      </View>
      <Press testID="books-open" onPress={() => router.push({ pathname: "/book/make", params: { book } })} glow={25} style={[s.open, { borderColor: colors.rim, boxShadow: `0 6px 18px ${colors.bubbleSheenB}, 0 0 14px ${colors.bubbleGlow}` }]}>
        <LiquidFill round={25} />
        <BookOpen size={17} color={colors.ink} />
        <Txt v="card" color={colors.ink}>
          Open book
        </Txt>
      </Press>
      <Shelf testID="books-views" title="Saved views" items={options.views.map((v) => ({ key: v.id, label: busy === v.id ? "Ban rahi hai..." : v.name, go: () => void view(v) }))} />
      {line ? <Problem testID="books-view-error" line={line} /> : null}
      <Shelf testID="books-monthly" title="Monthly books" items={options.monthly.books.map((m) => ({ key: m.id, label: `${m.month} · ${m.period}`, go: () => router.push(`/book/${m.id}`) }))} />
      <Shelf testID="books-recent" title="Made just now" items={made.map((m) => ({ key: m.id, label: m.title, go: () => router.push(`/book/${m.id}`) }))} />
    </View>
  );
}

/** A row of glowing book chips; nothing shown when the row is empty. */
function Shelf({ title, items, testID }: { title: string; items: { key: string; label: string; go: () => void }[]; testID: string }) {
  const { colors } = useTheme();
  if (items.length === 0) return null;
  return (
    <View style={s.gap} testID={testID}>
      <Txt v="micro" muted>
        {title}
      </Txt>
      <View style={s.bleed}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.chips}>
          {items.map((it) => (
            <Press key={it.key} slop={4} testID={`${testID}-${it.key}`} onPress={it.go} style={[s.chip, { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 12px ${colors.bubbleGlow}` }]}>
              <Txt v="label">{it.label}</Txt>
            </Press>
          ))}
        </ScrollView>
      </View>
    </View>
  );
}

export function Books({ catalog, options, onAgain }: { catalog: Catalog; options: Load<UniversalOptions>; onAgain: () => void }) {
  const router = useRouter();
  const { colors } = useTheme();
  const index = reportIndex(catalog);
  const others = OTHER_BOOKS.flatMap((id) => index.get(id) ?? []);
  if (options.kind === "refused" && others.length === 0) return null;
  return (
    <View style={s.gap} testID="books-section">
      <Txt v="title">Books</Txt>
      {options.kind === "ok" ? <Universal options={options.data} /> : null}
      {options.kind === "loading" ? <GlassCard style={s.skeleton} /> : null}
      {options.kind === "line" ? <Problem testID="books-error" line={options.line} onAgain={onAgain} /> : null}
      {others.length > 0 ? (
        <>
          <Txt v="micro" muted>
            Other books
          </Txt>
          <View style={s.bleed}>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.chips}>
              {others.map((r) => (
                <Press key={r.id} slop={4} testID={`other-book-${r.id}`} onPress={() => router.push(`/report/${r.id}`)} style={[s.chip, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim, boxShadow: `0 0 12px ${colors.bubbleGlow}` }]}>
                  <Txt v="label">{r.name}</Txt>
                </Press>
              ))}
            </ScrollView>
          </View>
        </>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  gap: { gap: space.sm },
  bleed: { marginHorizontal: -space.lg },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  small: { height: 28, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center" },
  skeleton: { height: 160 },
  open: { height: 50, borderRadius: 25, borderWidth: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm, overflow: "hidden" },
  chips: { height: 56, alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  chip: { height: 36, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", flexShrink: 0 },
});
