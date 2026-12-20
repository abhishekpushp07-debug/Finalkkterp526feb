import { StyleSheet, View } from "react-native";

import { Footer, Levels } from "@/src/report/Footer";
import type { Entity, Params, ReportAnswer } from "@/src/report/types";
import { gutter, space } from "@/src/theme";
import { LiquidTabs } from "@/src/ui/Bubble";
import { Txt } from "@/src/ui/Txt";

export function Entities({ label, entities, value, onChange, picked }: { label: string; entities: Entity[]; value: string; onChange: (k: string) => void; picked?: Entity }) {
  return (
    <View style={s.top} testID="report-entities">
      {label ? (
        <Txt v="micro" muted>
          {label}
        </Txt>
      ) : null}
      <View style={s.bleed}>
        <LiquidTabs testPrefix="entity" items={entities.map((e) => ({ key: e.key, label: e.title }))} value={value} onChange={onChange} />
      </View>
      {picked?.subtitle || picked?.tag ? (
        <Txt v="small" muted>
          {[picked.subtitle, picked.tag].filter(Boolean).join(" · ")}
        </Txt>
      ) : null}
    </View>
  );
}

/** The report's end: the website's levels, the files row and (Phase 69 REQ-1046) the website's "Abhi ka" time. */
export function ReportFoot({ answer, depth, id, params, files }: { answer: ReportAnswer | null; depth: number; id: string; params: Params; files: string[] }) {
  return (
    <View style={s.foot}>
      {answer ? <Levels levels={answer.levels} depth={depth} /> : null}
      <Footer id={id} params={params} files={files} />
    </View>
  );
}

const s = StyleSheet.create({
  foot: { gap: space.md, marginTop: space.md },
  top: { gap: space.sm },
  bleed: { marginHorizontal: -gutter },
});
