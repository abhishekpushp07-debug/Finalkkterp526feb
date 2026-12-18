import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { BRAND } from "@/src/brand";
import { useSession } from "@/src/door";
import { day } from "@/src/format";
import { Books } from "@/src/home/Books";
import { CheckingStrip } from "@/src/home/CheckingStrip";
import { Grid } from "@/src/home/Grid";
import { Naye } from "@/src/home/Naye";
import { Pinned } from "@/src/home/Pinned";
import { ProfileBubble } from "@/src/home/ProfileBubble";
import { Stories } from "@/src/home/Stories";
import { useShell } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { BAR_HEIGHT } from "@/src/ui/BottomBar";
import { Frame } from "@/src/ui/Frame";
import { Empty } from "@/src/ui/Empty";
import { Problem } from "@/src/ui/Problem";
import { Bone } from "@/src/ui/Shimmer";
import { SlowLine } from "@/src/ui/SlowLine";
import { Txt } from "@/src/ui/Txt";

export default function Home() {
  const insets = useSafeAreaInsets();
  const session = useSession();
  const { version, catalog, checking, options, reload } = useShell();
  const name = session?.person.name ?? "";
  // D-50 (5.4 §6): the company name from /version for everyone (a Checker has no /universal/options); the older source stays the fallback
  const told = version.kind === "ok" ? version.data.company : null;
  const company = told?.name || (options.kind === "ok" ? options.data.company : "");
  const sub = [[name, company].filter(Boolean).join(" · "), version.kind === "ok" ? day(version.data.server_day) : ""].filter(Boolean).join("\n");
  const busy = [version, catalog, checking, options].some((l) => l.kind === "ok" && l.busy);
  const failed = [version, catalog].find((l) => l.kind === "line" || l.kind === "refused");
  return (
    <Frame testID="home" title={BRAND.name} brand tall sub={sub} right={<ProfileBubble name={name} />} busy={busy} onRefresh={reload} bottom={BAR_HEIGHT + insets.bottom} gap={space.section}>
      {told?.closes_at ? <Closing day={told.closes_at} /> : null}
      {/* 5.6 §3: this person's pins at the very top (none → nothing) */}
      {catalog.kind === "ok" ? <Pinned catalog={catalog.data} /> : null}
      {catalog.kind === "ok" ? <Stories catalog={catalog.data} /> : null}
      <CheckingStrip />
      {failed && (failed.kind === "line" || failed.kind === "refused") ? <Problem testID="home-error" line={failed.line} onAgain={reload} /> : null}
      {catalog.kind === "loading" ? <Skeleton /> : null}
      {catalog.kind === "ok" && catalog.data.empty?.text ? <Empty testID="home-empty" line={catalog.data.empty.text} fix={catalog.data.empty.fix} /> : null}
      {catalog.kind === "ok" ? (
        <>
          <Grid catalog={catalog.data} />
          <Books catalog={catalog.data} options={options} onAgain={reload} />
          <Naye catalog={catalog.data} />
        </>
      ) : null}
    </Frame>
  );
}

/** D-50: the Owner asked to close the company → one calm rose line with the website's day. */
function Closing({ day: at }: { day: string }) {
  const { colors } = useTheme();
  return (
    <View testID="home-closes" style={[s.closes, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
      <Txt v="small" color={colors.roseInk}>{`Company ${day(at)} ko band hogi`}</Txt>
    </View>
  );
}

function Skeleton() {
  return (
    <View testID="home-skeleton" style={s.gap}>
      <SlowLine testID="home-skeleton-slow" />
      {/* D-60: the Home shapes: the report grid's tiles (100 high, two a row) */}
      <View style={s.row}>
        <Bone style={s.tile} />
        <Bone style={s.tile} />
      </View>
      <View style={s.row}>
        <Bone style={s.tile} />
        <Bone style={s.tile} />
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  gap: { gap: space.md },
  closes: { borderRadius: radius.md, borderWidth: 1, paddingHorizontal: space.lg, paddingVertical: space.md },
  row: { flexDirection: "row", gap: space.md },
  tile: { flex: 1, height: 100 },
});
