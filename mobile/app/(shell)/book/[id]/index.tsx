import { useLocalSearchParams, useRouter } from "expo-router";
import { ChevronRight, RefreshCw } from "@/src/icons";
import { useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { madeOf, prepare } from "@/src/books/book";
import { BookFile } from "@/src/books/BookFile";
import { useJob, useOutline } from "@/src/books/job";
import { LiquidProgress } from "@/src/books/LiquidProgress";
import { useShell } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { Txt } from "@/src/ui/Txt";

/** One book: liquid progress while it is made, then its outline as lucid cards and the book's PDF / Excel (REQ-163..172). */
export default function BookScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const look = useJob(id);
  const { options } = useShell();
  const done = look.kind === "done";
  const outline = useOutline(id, done);
  const made = madeOf(id);
  const [again, setAgain] = useState<string | null>(null);
  const job = done ? look.job : null;
  const pagesOf = new Map((job?.sections ?? []).map((c) => [c.key, c.pages]));

  // A book the website no longer keeps: the same state is prepared again (REQ-172).
  const redo = async () => {
    const state = job?.state ?? made?.state;
    if (!state) return;
    setAgain(null);
    const got = await prepare(state, made?.title ?? job?.meta?.title ?? "Universal Report");
    if ("id" in got) router.replace(`/book/${got.id}`);
    else setAgain(got.line);
  };

  return (
    <Frame testID="book" title={made?.title ?? job?.meta?.title ?? "Universal Report"} sub={job?.meta?.period.text} back bottom={insets.bottom}>
      {look.kind === "waiting" ? (
        <GlassCard testID="book-progress" style={s.card}>
          <Txt v="card">Book ban rahi hai</Txt>
          <LiquidProgress done={false} testID="book-progress-bar" />
          <Txt v="small" muted testID="book-progress-step">
            {look.step || " "}
          </Txt>
        </GlassCard>
      ) : null}
      {/* F-36-2: a failed job without its error gets the app's line, never an empty card (REQ-820) */}
      {look.kind === "failed" ? <Problem testID="book-failed" line={look.error || "This book could not be made"} /> : null}
      {look.kind === "line" ? (
        <View style={s.gap}>
          <Problem testID="book-gone" line={look.line} />
          {made || options.kind === "ok" ? (
            <Press
              testID="book-prepare-again" squish
              onPress={() => (made ? void redo() : router.replace({ pathname: "/book/make", params: { book: options.kind === "ok" ? (options.data.books[0]?.key ?? "") : "" } }))} style={[s.again, { borderColor: colors.rim }]}>
              <LiquidFill round={25} />
              <RefreshCw size={16} color={colors.ink} />
              <Txt v="card" color={colors.ink}>
                Prepare again
              </Txt>
            </Press>
          ) : null}
          {again ? <Problem testID="book-prepare-again-error" line={again} /> : null}
        </View>
      ) : null}

      {job ? (
        <>
          <GlassCard testID="book-meta" style={s.card}>
            <LiquidProgress done testID="book-progress-full" />
            <Txt v="small" muted>
              {[job.meta?.company, job.meta?.scope, job.meta?.generated_at].filter(Boolean).join(" · ")}
            </Txt>
            <View style={s.files}>
              <BookFile id={id} fmt="pdf" title="PDF" />
              <BookFile id={id} fmt="xlsx" title="Excel" />
            </View>
          </GlassCard>
          {outline === null ? <ActivityIndicator color={colors.teal} /> : null}
          {outline && "line" in outline ? <Problem testID="book-outline-error" line={outline.line} /> : null}
          {outline && "chapters" in outline
            ? outline.chapters.map((c, i) => (
                <Press key={c.key} testID={`book-outline-${c.key}`} onPress={() => router.push(`/book/${id}/${c.key}`)}>
                  <GlassCard style={s.chapter}>
                    <View style={[s.num, { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 12px ${colors.bubbleGlow}` }]}>
                      <Txt v="label">{i + 1}</Txt>
                    </View>
                    <View style={s.grow}>
                      <Txt v="card">{c.title}</Txt>
                      {c.tagline ? (
                        <Txt v="small" muted lines={2}>
                          {c.tagline}
                        </Txt>
                      ) : null}
                      {c.error ? (
                        <Txt v="caption" color={colors.roseInk}>
                          {c.error}
                        </Txt>
                      ) : null}
                      {(pagesOf.get(c.key) ?? c.pages.length) > 0 ? (
                        <Txt v="caption" color={colors.teal} testID={`book-outline-${c.key}-pages`}>{`${pagesOf.get(c.key) ?? c.pages.length} pages`}</Txt>
                      ) : null}
                    </View>
                    <ChevronRight size={18} color={colors.muted} />
                  </GlassCard>
                </Press>
              ))
            : null}
        </>
      ) : null}
    </Frame>
  );
}

const s = StyleSheet.create({
  gap: { gap: space.md },
  card: { padding: space.lg, gap: space.md },
  files: { flexDirection: "row", gap: space.md },
  chapter: { minHeight: 76, padding: space.lg, flexDirection: "row", alignItems: "center", gap: space.md },
  num: { width: 34, height: 34, borderRadius: 17, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  grow: { flex: 1, gap: 2 },
  again: { height: 50, borderRadius: radius.pill, borderWidth: 1, overflow: "hidden", flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm },
});
