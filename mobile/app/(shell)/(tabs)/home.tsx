import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useSession } from "@/src/door";
import { day } from "@/src/format";
import { Books } from "@/src/home/Books";
import { CheckingStrip } from "@/src/home/CheckingStrip";
import { Grid } from "@/src/home/Grid";
import { ProfileBubble } from "@/src/home/ProfileBubble";
import { Stories } from "@/src/home/Stories";
import { useShell } from "@/src/shell";
import { radius, space } from "@/src/theme";
import { BAR_HEIGHT } from "@/src/ui/BottomBar";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Problem } from "@/src/ui/Problem";

export default function Home() {
  const insets = useSafeAreaInsets();
  const session = useSession();
  const { version, catalog, checking, options, reload } = useShell();
  const name = session?.person.name ?? "";
  const company = options.kind === "ok" ? options.data.company : "";
  const sub = [[name, company].filter(Boolean).join(" · "), version.kind === "ok" ? day(version.data.server_day) : ""].filter(Boolean).join("\n");
  const busy = [version, catalog, checking, options].some((l) => l.kind === "ok" && l.busy);
  const failed = [version, catalog].find((l) => l.kind === "line" || l.kind === "refused");
  return (
    <Frame testID="home" title="धर्म" brand tall sub={sub} right={<ProfileBubble name={name} />} busy={busy} onRefresh={reload} bottom={BAR_HEIGHT + insets.bottom}>
      {catalog.kind === "ok" ? <Stories catalog={catalog.data} /> : null}
      <CheckingStrip />
      {failed && (failed.kind === "line" || failed.kind === "refused") ? <Problem testID="home-error" line={failed.line} onAgain={reload} /> : null}
      {catalog.kind === "loading" ? <Skeleton /> : null}
      {catalog.kind === "ok" ? (
        <>
          <Grid catalog={catalog.data} />
          <Books catalog={catalog.data} options={options} onAgain={reload} />
        </>
      ) : null}
    </Frame>
  );
}

function Skeleton() {
  return (
    <View testID="home-skeleton" style={s.gap}>
      <View style={s.row}>
        {[0, 1, 2, 3, 4].map((i) => (
          <GlassCard key={i} style={s.story} />
        ))}
      </View>
      <View style={s.row}>
        <GlassCard style={s.tile} />
        <GlassCard style={s.tile} />
      </View>
      <View style={s.row}>
        <GlassCard style={s.tile} />
        <GlassCard style={s.tile} />
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  gap: { gap: space.md },
  row: { flexDirection: "row", gap: space.md },
  story: { width: 60, height: 60, borderRadius: radius.pill },
  tile: { flex: 1, height: 112 },
});
