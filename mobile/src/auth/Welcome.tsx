import Animated from "react-native-reanimated";
import { useEnter } from "@/src/motion";
import { ChevronRight, KeyRound } from "@/src/icons";
import { type ReactNode, useState } from "react";
import { StyleSheet, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";

import { JoinForm } from "@/src/auth/JoinForm";
import { NewCompanyForm } from "@/src/auth/NewCompanyForm";
import { SignInForm } from "@/src/auth/SignInForm";
import { BRAND } from "@/src/brand";
import { radius, space, useTheme } from "@/src/theme";
import { Segmented } from "@/src/ui/Bubble";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

type Tab = "signin" | "new" | "join";
const TABS: { key: Tab; label: string }[] = [
  { key: "signin", label: "Sign in" },
  { key: "new", label: "New company" },
  { key: "join", label: "Join company" },
];

/** Pocket 3 (D-15): the frosted Welcome sheet over Darshan — liquid tabs Sign in · New company · Join company and the link-code row. */
export function Welcome({ onClose, onLinkCode }: { onClose: () => void; onLinkCode: () => void }) {
  const { colors } = useTheme();
  const [tab, setTab] = useState<Tab>("signin");
  const tabs = BRAND.signUpVisible ? TABS : TABS.slice(0, 1);
  return (
    <Sheet testID="welcome" title={BRAND.welcome.title} onClose={onClose}>
      <KeyboardAwareScrollView bottomOffset={space.xl} keyboardShouldPersistTaps="handled" contentContainerStyle={s.body}>
        <Txt v="small" muted style={s.line} testID="welcome-line">
          {BRAND.welcome.line}
        </Txt>
        {tabs.length > 1 ? <Segmented testPrefix="welcome-tab" items={tabs} value={tab} onChange={(k) => setTab(k as Tab)} /> : null}
        {/* Phase 59 pocket 13: the chosen tab's form fades in (180 ms; reduce-motion instant). Same forms, same order. */}
        <TabFade key={tab} on={tabs.length > 1}>
          {tab === "signin" ? <SignInForm onBlank={onClose} /> : null}
          {tab === "new" ? <NewCompanyForm onBlank={onClose} /> : null}
          {tab === "join" ? <JoinForm onDone={onClose} /> : null}
        </TabFade>
        {/* Pocket 8: the old 8-digit link-code way (unchanged keypad). */}
        <Press testID="welcome-link-code" label={BRAND.welcome.linkCode} glow={radius.pill} onPress={onLinkCode} style={[s.link, { borderColor: colors.rim }]}>
          <KeyRound size={16} color={colors.muted} />
          <Txt v="label" color={colors.muted} style={s.grow}>
            {BRAND.welcome.linkCode}
          </Txt>
          <ChevronRight size={16} color={colors.muted} />
        </Press>
        <View style={s.end} />
      </KeyboardAwareScrollView>
    </Sheet>
  );
}

const s = StyleSheet.create({
  body: { gap: space.md },
  line: { paddingHorizontal: space.xl },
  link: { marginHorizontal: space.lg, minHeight: 44, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  grow: { flex: 1 },
  end: { height: space.xs },
});

function TabFade({ on, children }: { on: boolean; children: ReactNode }) {
  const enter = useEnter(on ? "fade" : null);
  return <Animated.View style={enter}>{children}</Animated.View>;
}
