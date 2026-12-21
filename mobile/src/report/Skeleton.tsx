import { StyleSheet, View } from "react-native";

import type { Bone as Shape } from "@/src/report/shape";
import { space } from "@/src/theme";
import { Bone } from "@/src/ui/Shimmer";
import { SlowLine } from "@/src/ui/SlowLine";

/** D-60 + Phase 69 REQ-1044: the shape of what comes: the report's own last shape (shape.ts), else two tile rows and a table. */
const PLAIN: Shape[] = [{ k: "note" }, { k: "tiles", n: 2 }, { k: "table" }];

export function Skeleton({ shape, onAgain }: { shape?: Shape[]; onAgain?: () => void }) {
  return (
    <View style={s.top} testID="report-skeleton">
      <SlowLine testID="report-skeleton-slow" onAgain={onAgain} />
      {(shape?.length ? shape : PLAIN).map((b, i) => (
        <BoneOf key={`${b.k}-${i}`} b={b} />
      ))}
    </View>
  );
}

function BoneOf({ b }: { b: Shape }) {
  if (b.k === "tiles")
    return Array.from({ length: b.n ?? 1 }, (_, r) => (
      <View key={r} style={s.pair}>
        <Bone style={[s.boneTile, s.flex]} />
        <Bone style={[s.boneTile, s.flex]} />
      </View>
    ));
  if (b.k === "table") return [<Bone key="h" style={s.boneHead} />, ...[0, 1, 2].map((r) => <Bone key={r} style={s.boneRow} />)];
  return <Bone style={b.k === "headline" ? s.boneHero : b.k === "facts" ? s.boneFacts : b.k === "heading" ? s.boneHead : s.boneLine} />;
}

const s = StyleSheet.create({
  top: { gap: space.sm },
  boneLine: { height: 14, width: "70%", borderRadius: 7 },
  boneTile: { height: 84 },
  boneHead: { height: 18, width: "45%", borderRadius: 9, marginTop: space.sm },
  boneRow: { height: 68, borderRadius: 16 },
  boneHero: { height: 112, borderRadius: 20 },
  boneFacts: { height: 150, borderRadius: 20 },
  pair: { flexDirection: "row", gap: space.sm },
  flex: { flex: 1 },
});
