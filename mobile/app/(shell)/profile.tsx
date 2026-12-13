import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { ChevronRight, Library } from "lucide-react-native";
import { useCallback, useState } from "react";
import { StyleSheet, View } from "react-native";

import { call, closeSession, useSession } from "@/src/door";
import { forgetKey, readKey } from "@/src/keystore";
import { GUIDE, PIPELINE } from "@/src/pipeline";
import { Avatar } from "@/src/home/ProfileBubble";
import { useShell } from "@/src/shell";
import { chooseTheme, radius, space, useTheme } from "@/src/theme";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { Toggle } from "@/src/ui/Toggle";
import { ToneBubble } from "@/src/ui/ToneBubble";
import { Txt } from "@/src/ui/Txt";

async function unlink() {
  const key = await readKey();
  if (key) await call("/phone/unlink", { device_key: key });
  await forgetKey();
  closeSession();
}

export default function Profile() {
  const router = useRouter();
  const { colors, scheme, tone } = useTheme();
  const session = useSession();
  const { version, options } = useShell();
  const [asking, setAsking] = useState(false);
  const close = useCallback(() => setAsking(false), []);
  const person = version.kind === "ok" ? version.data.person : null;
  const role = person?.super_admin && !person.owner ? "Super Admin" : person?.owner ? "Owner" : "";
  const company = options.kind === "ok" ? options.data.company : "";
  const server = version.kind === "ok" ? version.data.guide_version : "";
  const differs = server !== "" && server !== GUIDE;
  return (
    <View style={s.root}>
      <Frame testID="profile" title="Profile" back>
        <GlassCard testID="profile-person" style={[s.card, s.person]}>
          <Avatar name={session?.person.name ?? ""} size={76} testID="profile-avatar" />
          <View style={s.grow}>
            <Txt v="title" testID="profile-name">
              {session?.person.name}
            </Txt>
            <Txt v="small" muted testID="profile-company">
              {[company, role].filter(Boolean).join(" · ")}
            </Txt>
          </View>
        </GlassCard>

        <Txt v="micro" muted style={s.section}>
          Settings
        </Txt>
        <GlassCard testID="settings" style={s.card}>
          <View style={s.controls}>
            <Txt v="label" style={s.grow}>
              {scheme === "dark" ? "Dark" : "Light"}
            </Txt>
            <Toggle morph testID="settings-theme-switch" label="Light / Dark" on={scheme === "dark"} onChange={(on) => chooseTheme(on ? "dark" : "light")} />
          </View>
          <View style={[s.group, { borderTopColor: colors.divider }]}>
            <Press testID="settings-unlink" glow={radius.pill} onPress={() => setAsking(true)} style={[s.unlink, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
              <LinearGradient pointerEvents="none" colors={[colors.rimSoft, "transparent"]} end={{ x: 0.5, y: 0.8 }} style={[StyleSheet.absoluteFill, s.pill]} />
              <Txt v="label" color={tone.rose}>
                Unlink
              </Txt>
            </Press>
          </View>
          <View style={[s.versions, { borderTopColor: colors.divider }]}>
            <Txt v="label" style={s.grow} testID="settings-guide">
              {`Guide ${GUIDE} · ${PIPELINE}`}
            </Txt>
            <Txt v="label" color={differs ? colors.warning : colors.muted} testID="settings-server-version">
              {server ? `Server ${server}` : ""}
            </Txt>
          </View>
        </GlassCard>

        <Press testID="profile-masters" glow={radius.md} onPress={() => router.push("/masters")}>
          <GlassCard style={[s.card, s.controls]}>
            <ToneBubble icon={Library} tone="teal" size={36} shadow={false} />
            <Txt v="card" style={s.grow}>
              Masters
            </Txt>
            <ChevronRight size={18} color={colors.muted} />
          </GlassCard>
        </Press>
      </Frame>
      {asking ? (
        <Sheet testID="unlink-sheet" title="Unlink this phone?" onClose={close}>
          <View style={s.answers}>
            <Press testID="unlink-no" onPress={close} style={[s.answer, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
              <Txt v="card">No</Txt>
            </Press>
            <Press testID="unlink-yes" onPress={() => void unlink()} style={[s.answer, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
              <Txt v="card" color={tone.rose}>
                Yes
              </Txt>
            </Press>
          </View>
        </Sheet>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1 },
  card: { padding: space.lg, gap: space.xs },
  person: { flexDirection: "row", alignItems: "center", gap: space.lg },
  group: { marginTop: space.md, paddingTop: space.md, borderTopWidth: StyleSheet.hairlineWidth },
  pill: { borderRadius: radius.pill },
  section: { marginTop: space.sm },
  controls: { flexDirection: "row", alignItems: "center", gap: space.md, minHeight: 36 },
  grow: { flex: 1 },
  unlink: { height: 44, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", alignItems: "center", overflow: "hidden" },
  versions: { flexDirection: "row", alignItems: "center", gap: space.md, marginTop: space.md, paddingTop: space.md, borderTopWidth: StyleSheet.hairlineWidth },
  answers: { flexDirection: "row", gap: space.md, paddingHorizontal: space.xl },
  answer: { flex: 1, height: 52, borderRadius: radius.pill, borderWidth: 1, alignItems: "center", justifyContent: "center" },
});
