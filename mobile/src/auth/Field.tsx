import { type ReactNode, useState } from "react";
import { StyleSheet, TextInput, View } from "react-native";

import { font, radius, space, useTheme } from "@/src/theme";
import { IrisRim } from "@/src/ui/flux/Iris";
import { Pane } from "@/src/ui/glass/Material";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** code: 6 letters/digits, auto-uppercase · phone: 10 digits · pin: 4 digits, hidden · digits: 4 digits · text: a name. */
export type Kind = "code" | "phone" | "pin" | "digits" | "text";

const onlyDigits = (t: string) => t.replace(/\D/g, "");
const KINDS: Record<Kind, { max: number; pad: boolean; clean: (t: string) => string }> = {
  code: { max: 6, pad: false, clean: (t) => t.replace(/[^A-Za-z0-9]/g, "").toUpperCase() },
  phone: { max: 10, pad: true, clean: onlyDigits },
  pin: { max: 4, pad: true, clean: onlyDigits },
  digits: { max: 4, pad: true, clean: onlyDigits },
  text: { max: 80, pad: false, clean: (t) => t },
};

/** True when the box holds a complete value (6-char code, 10-digit phone, 4 digits, or any name). */
export const full = (kind: Kind, v: string) => (kind === "text" ? v.trim().length > 0 : v.length === KINDS[kind].max);

type Props = { label: string; kind: Kind; value: string; onChange: (v: string) => void; testID: string; hint?: string };

/** One sign-in box: label above, glass input, teal focus glow (the master form's box). Nothing typed is ever logged or kept. */
export function Field({ label, kind, value, onChange, testID, hint }: Props) {
  const { colors } = useTheme();
  const [focus, setFocus] = useState(false);
  const k = KINDS[kind];
  const glow = focus ? { borderColor: colors.teal, boxShadow: `0 0 0 3px ${colors.bubbleGlow}` } : { borderColor: colors.borderStrong };
  return (
    <View style={s.row}>
      <Txt v="caption" color={colors.onSurfaceSecondary}>{label}</Txt>
      <TextInput
        testID={testID}
        accessibilityLabel={label}
        value={value}
        onChangeText={(t) => onChange(k.clean(t).slice(0, k.max))}
        onFocus={() => setFocus(true)}
        onBlur={() => setFocus(false)}
        keyboardType={k.pad ? "number-pad" : "default"}
        autoCapitalize={kind === "code" ? "characters" : kind === "text" ? "words" : "none"}
        autoCorrect={false}
        autoComplete="off"
        importantForAutofill="no"
        secureTextEntry={kind === "pin"}
        placeholder={hint}
        placeholderTextColor={colors.muted}
        style={[s.box, { backgroundColor: colors.surfaceTertiary, color: colors.onSurface, fontFamily: font("Regular") }, kind === "pin" || kind === "code" ? s.spaced : null, glow]}
      />
    </View>
  );
}

/** The website's own line for a refusal, shown as given (D-18). An empty line (blank answer) shows nothing. */
export function Said({ line, testID }: { line: string | null; testID: string }) {
  const { colors } = useTheme();
  if (!line) return null;
  return (
    <Txt v="label" color={colors.roseInk} testID={testID}>
      {line}
    </Txt>
  );
}

/** The glossy main pill (lens fill, ink text); dimmed and silent until the form is complete. */
export function SendPill({ label, onPress, ready, testID }: { label: string; onPress: () => void; ready: boolean; testID: string }) {
  const { colors } = useTheme();
  return (
    <Press testID={testID} label={label} onPress={ready ? onPress : undefined} glow={25} squish style={[s.pill, { borderColor: colors.rim, boxShadow: `0 6px 18px ${colors.bubbleSheenB}, 0 0 14px ${colors.bubbleGlow}` }, !ready && s.dim]}>
      <LiquidFill round={25} />
      <Txt v="card" color={colors.ink}>
        {label}
      </Txt>
    </Press>
  );
}

/** The frosted pane each form sits on, with the faint rose rim and glow. */
export function FormPane({ children, testID }: { children: ReactNode; testID: string }) {
  const { colors } = useTheme();
  const [box, setBox] = useState({ w: 0, h: 0 });
  return (
    <View testID={testID} onLayout={(e) => setBox({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height })} style={[s.pane, { backgroundColor: colors.paneFill, borderColor: colors.bubbleRim, boxShadow: `0 0 18px ${colors.bubbleGlow}` }]}>
      <Pane radius={radius.lg} />
      <IrisRim width={box.w} height={box.h} radius={radius.lg} soft />
      {children}
    </View>
  );
}

const s = StyleSheet.create({
  row: { gap: space.xs },
  box: { minHeight: 48, borderRadius: radius.md, borderWidth: 1, paddingHorizontal: space.lg, fontSize: 15, outlineWidth: 0, outlineStyle: "none" as never },
  spaced: { letterSpacing: 2 },
  pill: { height: 50, borderRadius: 25, borderWidth: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm, overflow: "hidden", marginTop: space.xs },
  dim: { opacity: 0.85 },
  pane: { marginHorizontal: space.lg, padding: space.lg, gap: space.md, borderRadius: radius.lg, borderWidth: 1 },
});
