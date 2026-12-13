import { useLocalSearchParams } from "expo-router";
import { ChevronLeft, ChevronRight } from "lucide-react-native";
import { useState } from "react";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useOutline } from "@/src/books/job";
import { ReportBody } from "@/src/report/ReportBody";
import { useReport } from "@/src/report/useReport";
import { radius, space, useTheme } from "@/src/theme";
import { Frame, useHeadHeight } from "@/src/ui/Frame";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

const NO_FILTERS = { shown: false, searchable: false, count: 0, open: () => undefined };

/** A book chapter drawn by the Phase 2 renderer; a chapter with pages pages through `page?index=N` (REQ-167, REQ-168). */
export default function BookChapter() {
  const { id, key } = useLocalSearchParams<{ id: string; key: string }>();
  const insets = useSafeAreaInsets();
  const head = useHeadHeight();
  const outline = useOutline(id, true);
  const chapter = outline && "chapters" in outline ? outline.chapters.find((c) => c.key === key) : undefined;
  const pages = chapter?.pages ?? [];
  const [index, setIndex] = useState<number | null>(null);
  const base = `/universal/books/${id}/chapters/${key}`;
  const report = useReport(`${id}:${key}`, index === null ? {} : { index }, index === null ? base : `${base}/page`);
  const sub = index === null ? chapter?.used : `Page ${index + 1} of ${pages.length}`;

  return (
    <Frame testID="book-chapter" title={chapter?.title ?? key} sub={sub} back fixed>
      <ReportBody
        id={`${id}:${key}`}
        params={{}}
        depth={0}
        files={[]}
        report={report}
        bare
        top={head + space.md}
        bottom={insets.bottom + space.xxl}
        filters={NO_FILTERS}
        header={pages.length ? <Pager index={index} count={pages.length} name={index === null ? "" : (pages[index]?.title ?? "")} onChange={setIndex} /> : undefined}
      />
    </Frame>
  );
}

/** Chapter ↔ its pages: ‹ page n of m ›; before page 1 is the chapter itself. */
function Pager({ index, count, name, onChange }: { index: number | null; count: number; name: string; onChange: (i: number | null) => void }) {
  const { colors } = useTheme();
  const prev = index === null ? null : index === 0 ? null : index - 1;
  const atStart = index === null;
  const atEnd = index === count - 1;
  return (
    <View testID="book-pager" style={[s.pager, { backgroundColor: colors.surfaceSecondary, borderColor: colors.bubbleRim, boxShadow: `0 0 14px ${colors.bubbleGlow}` }]}>
      <Press testID="book-pager-prev" label="Previous page" onPress={atStart ? undefined : () => onChange(prev)} style={s.step}>
        <ChevronLeft size={20} color={atStart ? colors.border : colors.onSurface} />
      </Press>
      <View style={s.mid}>
        <Txt v="label" testID="book-pager-at">
          {index === null ? `Chapter · ${count} pages` : `Page ${index + 1} of ${count}`}
        </Txt>
        {name ? (
          <Txt v="caption" muted lines={1} testID="book-pager-name">
            {name}
          </Txt>
        ) : null}
      </View>
      <Press testID="book-pager-next" label="Next page" onPress={atEnd ? undefined : () => onChange(index === null ? 0 : index + 1)} style={s.step}>
        <ChevronRight size={20} color={atEnd ? colors.border : colors.onSurface} />
      </Press>
    </View>
  );
}

const s = StyleSheet.create({
  pager: { height: 56, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", marginBottom: space.sm },
  step: { width: 52, height: 52, alignItems: "center", justifyContent: "center" },
  mid: { flex: 1, alignItems: "center" },
});
