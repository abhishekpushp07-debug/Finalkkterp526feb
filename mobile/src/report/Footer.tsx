import { FileDown, FileText, ShieldCheck } from "@/src/icons";
import { ActivityIndicator, ScrollView, StyleSheet, View } from "react-native";

import { LiquidProgress } from "@/src/books/LiquidProgress";
import { indian } from "@/src/format";
import { CheckSheet } from "@/src/report/CheckSheet";
import { type FileJob, runFile, useRun } from "@/src/report/fileRuns";
import type { Params } from "@/src/report/types";
import { query } from "@/src/report/useReport";
import { radius, space, useTheme } from "@/src/theme";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

export function Levels({ levels, depth }: { levels: string[]; depth: number }) {
  const { colors } = useTheme();
  const here = Math.min(depth, levels.length - 1);
  if (levels.length < 2) return null;
  return (
    <View style={s.levels} testID="report-levels">
      {levels.map((l, i) => (
        <View key={`${l}-${i}`} style={s.level}>
          {i > 0 ? (
            <Txt v="micro" muted>
              ›
            </Txt>
          ) : null}
          <View testID={i === here ? "report-level-current" : `report-level-${i}`} style={[s.levelChip, i === here && { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 10px ${colors.bubbleGlow}` }]}>
            <Txt v="micro" color={i === here ? colors.onSurface : colors.muted}>
              {l}
            </Txt>
          </View>
        </View>
      ))}
    </View>
  );
}

export function FileButton({ title, about, path, testID, icon, job }: { title: string; about?: string; path: string; testID: string; icon: "pdf" | "excel"; job?: FileJob }) {
  const { colors } = useTheme();
  const { busy, behind, count, line } = useRun(path);
  const Icon = icon === "pdf" ? FileText : FileDown;
  const go = () => void runFile(path, job);
  return (
    <View style={s.fileWrap}>
      <Press testID={testID} onPress={busy ? undefined : go} style={[s.pill, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
        {busy ? <ActivityIndicator size="small" color={colors.teal} /> : <Icon size={15} color={colors.onSurface} />}
        <Txt v="label">{busy ? "Ban raha hai..." : title}</Txt>
      </Press>
      {behind ? (
        <View style={s.job} testID={`${testID}-job`}>
          <LiquidProgress testID={`${testID}-job-bar`} done={false} part={count && count.total > 0 ? count.done / count.total : null} />
          <Txt v="caption" muted testID={`${testID}-job-count`}>
            {count && count.total > 0 ? `${indian(count.done)} / ${indian(count.total)}` : "Badi file · ban rahi hai…"}
          </Txt>
        </View>
      ) : null}
      {about ? (
        <Txt v="caption" muted testID={`${testID}-about`}>
          {about}
        </Txt>
      ) : null}
      {line ? (
        <Txt v="caption" testID={`${testID}-error`}>
          {line}
        </Txt>
      ) : null}
    </View>
  );
}

const FORMAT = { excel: "Excel", pdf: "PDF" } as const;

export function Footer({ id, params, files }: { id: string; params: Params; files: string[] }) {
  const { colors, tone } = useTheme();
  const ask = query(params);
  const tail = ask ? `?${ask}` : "";
  return (
    <View style={s.footer}>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.footRow}>
        {files
          .filter((f): f is keyof typeof FORMAT => f in FORMAT)
          .map((f) => (
            <FileButton key={f} testID={`report-file-${f}`} title={FORMAT[f]} icon={f} path={`/reports/${id}/files/${f}${tail}`} job={{ report: id, fmt: f, tail }} />
          ))}
        <Press testID="report-check" onPress={() => showOverlay(<CheckSheet path={`/check/${id}${tail}`} onClose={hideOverlay} />)} style={[s.pill, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
          <ShieldCheck size={15} color={tone.green} />
          <Txt v="label" color={tone.green}>
            Report check
          </Txt>
        </Press>
      </ScrollView>
    </View>
  );
}

const s = StyleSheet.create({
  levels: { flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 4 },
  level: { flexDirection: "row", alignItems: "center", gap: 4 },
  levelChip: { paddingHorizontal: space.sm, paddingVertical: 4, borderRadius: radius.pill, borderWidth: 1, borderColor: "transparent" },
  footer: { gap: space.sm },
  footRow: { gap: space.sm, alignItems: "flex-start" },
  fileWrap: { gap: 4 },
  job: { gap: 4, width: 160 },
  pill: { height: 40, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: 6 },
});
