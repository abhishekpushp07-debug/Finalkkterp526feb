import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { BookOpen, ChevronRight, Library, Moon, Sun, UserX } from "@/src/icons";
import { useCallback, useState } from "react";
import { StyleSheet, View } from "react-native";

import { call, closeSession, useSession } from "@/src/door";
import { forgetKey, forgetSignIn, readKey } from "@/src/keystore";
import { GUIDE, newerMinor, PIPELINE } from "@/src/pipeline";
import { signOutEverywhere, WORDS } from "@/src/account/close";
import { Avatar } from "@/src/home/ProfileBubble";
import { LegalLinks } from "@/src/home/LegalLinks";
import { useShell } from "@/src/shell";
import { chooseTheme, radius, space, useTheme } from "@/src/theme";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { LensSwitch } from "@/src/ui/LensSwitch";
import { ToneBubble } from "@/src/ui/ToneBubble";
import { SectionLabel } from "@/src/ui/SectionLabel";
import { Txt } from "@/src/ui/Txt";

const ROWS = [
  { id: "profile-help", to: "/help", icon: BookOpen, tone: "blue", text: "Madad · App kaise chalayein" },
  { id: "profile-masters", to: "/masters", icon: Library, tone: "teal", text: "Masters" },
  { id: "profile-account", to: "/account", icon: UserX, tone: "rose", text: "Account band karo" },
] as const;

async function unlink() {
  const key = await readKey();
  if (key) await call("/phone/unlink", { device_key: key });
  await forgetKey();
  closeSession();
}

/** D-19 / REQ-260 + D-51 (5.4 §6): POST /sign-out first (ends every session of this person: website, other computers,
 * phones); offline or refused it stays silent. Then code + phone are forgotten and the closed session shows Darshan. */
async function signOut() {
  await signOutEverywhere();
  await forgetSignIn();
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
  const company = (version.kind === "ok" && version.data.company?.name) || (options.kind === "ok" ? options.data.company : "");
  const server = version.kind === "ok" ? version.data.guide_version : "";
  // D-41: the website's guide is shown; a newer minor on the same pipeline keeps working (an info dot), only another pipeline is a warning
  const otherPipe = version.kind === "ok" && version.data.pipeline !== PIPELINE;
  const newer = server !== "" && newerMinor(server, GUIDE);
  // A website sign-in gets "Sign out"; a link-code phone keeps "Unlink" (D-19).
  const signedIn = Boolean(session?.code);
  const leave = signedIn ? "Sign out" : "Unlink";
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
            {session?.code ? (
              <Txt v="small" muted testID="profile-code">
                {`Company code ${session.code}`}
              </Txt>
            ) : null}
          </View>
        </GlassCard>

        <View style={s.section}>
          <SectionLabel text="Settings" />
        </View>
        <GlassCard testID="settings" style={s.card}>
          <View style={s.controls}>
            <Txt v="label" style={s.grow}>
              {scheme === "dark" ? "Dark" : "Light"}
            </Txt>
            <LensSwitch testID="settings-theme-switch" label="Light / Dark" on={scheme === "dark"} onChange={(on) => chooseTheme(on ? "dark" : "light")} off={{ text: "", Icon: Sun }} at={{ text: "", Icon: Moon }} />
          </View>
          <View style={[s.group, { borderTopColor: colors.divider }]}>
            <Press testID={signedIn ? "settings-signout" : "settings-unlink"} glow={radius.pill} onPress={() => setAsking(true)} style={[s.unlink, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
              <LinearGradient pointerEvents="none" colors={[colors.rimSoft, "transparent"]} end={{ x: 0.5, y: 0.8 }} style={[StyleSheet.absoluteFill, s.pill]} />
              <Txt v="label" color={tone.rose}>
                {leave}
              </Txt>
            </Press>
          </View>
          <LegalLinks />
          <View style={[s.versions, { borderTopColor: colors.divider }]}>
            <Txt v="label" style={s.grow} testID="settings-guide">
              {`Guide ${server || GUIDE} · ${PIPELINE}`}
            </Txt>
            {newer ? <View testID="settings-guide-newer" accessibilityLabel={`App ${GUIDE}`} style={[s.dot, { backgroundColor: colors.teal }]} /> : null}
            <Txt v="label" color={otherPipe ? colors.warning : colors.muted} testID="settings-server-version">
              {server ? `Server ${server}` : ""}
            </Txt>
          </View>
        </GlassCard>

        {/* Phase 85 REQ-1360: Madad (help + "Naya kya hai") sits with Masters and Account. */}
        {ROWS.map((r) => (
          <Press key={r.id} testID={r.id} glow={radius.md} onPress={() => router.push(r.to as never)}>
            <GlassCard style={[s.card, s.controls]}>
              <ToneBubble icon={r.icon} tone={r.tone} size={36} shadow={false} />
              <Txt v="card" style={s.grow}>
                {r.text}
              </Txt>
              <ChevronRight size={18} color={colors.muted} />
            </GlassCard>
          </Press>
        ))}
      </Frame>
      {asking ? (
        <Sheet testID={signedIn ? "signout-sheet" : "unlink-sheet"} title={signedIn ? "Sign out of this phone?" : "Unlink this phone?"} onClose={close}>
          {signedIn ? (
            <Txt v="small" muted style={s.words} testID="signout-words">
              {WORDS.signOut}
            </Txt>
          ) : null}
          <View style={s.answers}>
            <Press testID={signedIn ? "signout-no" : "unlink-no"} onPress={close} style={[s.answer, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
              <Txt v="card">No</Txt>
            </Press>
            <Press testID={signedIn ? "signout-yes" : "unlink-yes"} onPress={() => void (signedIn ? signOut() : unlink())} style={[s.answer, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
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
  dot: { width: 8, height: 8, borderRadius: 4 },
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
  words: { paddingHorizontal: space.xl, paddingBottom: space.md },
  answers: { flexDirection: "row", gap: space.md, paddingHorizontal: space.xl },
  answer: { flex: 1, height: 52, borderRadius: radius.pill, borderWidth: 1, alignItems: "center", justifyContent: "center" },
});
