import * as Clipboard from "expo-clipboard";
import { Check, Copy } from "@/src/icons";
import { useState } from "react";
import { Keyboard, StyleSheet, View } from "react-native";

import { enterNewCompany, type NewCompany, signupCompany } from "@/src/auth/client";
import { Field, FormPane, full, Said, SendPill } from "@/src/auth/Field";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** Pocket 5: a new company on the website; its code is shown (with copy) before Home opens. */
export function NewCompanyForm({ onBlank }: { onBlank: () => void }) {
  const [company, setCompany] = useState("");
  const [owner, setOwner] = useState("");
  const [phone, setPhone] = useState("");
  const [digits, setDigits] = useState("");
  const [pin, setPin] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [line, setLine] = useState<string | null>(null);
  const [made, setMade] = useState<NewCompany | null>(null);
  const ready = !busy && full("text", company) && full("text", owner) && full("phone", phone) && full("digits", digits) && full("pin", pin) && full("pin", confirm);
  const go = async () => {
    Keyboard.dismiss();
    setBusy(true);
    setLine(null);
    const a = await signupCompany({ company, owner, phone, digits, pin, confirm });
    setBusy(false);
    if (a.kind === "ok") {
      setPin("");
      setConfirm("");
      return setMade(a.data);
    }
    if (a.status === 451) return onBlank();
    setLine(a.line);
  };
  if (made) return <CodeCard made={made} onGo={() => void enterNewCompany(made, phone)} />;
  return (
    <FormPane testID="welcome-new-form">
      <Field testID="new-company-name" label="Company name" kind="text" value={company} onChange={setCompany} />
      <Field testID="new-owner-name" label="Owner name" kind="text" value={owner} onChange={setOwner} />
      <Field testID="new-phone" label="Phone" kind="phone" hint="10 digits" value={phone} onChange={setPhone} />
      <Field testID="new-digits" label="4 digits for the company code" kind="digits" hint="e.g. 5524" value={digits} onChange={setDigits} />
      <Field testID="new-pin" label="PIN" kind="pin" hint="4 digits" value={pin} onChange={setPin} />
      <Field testID="new-pin-confirm" label="Confirm PIN" kind="pin" hint="4 digits again" value={confirm} onChange={setConfirm} />
      <Said testID="new-line" line={line} />
      <SendPill testID="new-send" label={busy ? "Creating..." : "Create company"} ready={ready} onPress={() => void go()} />
    </FormPane>
  );
}

/** "Your company code: XX1234" with a copy button, then Home. */
function CodeCard({ made, onGo }: { made: NewCompany; onGo: () => void }) {
  const { colors } = useTheme();
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    if (await Clipboard.setStringAsync(made.company_code).catch(() => false)) setCopied(true);
  };
  return (
    <FormPane testID="new-success">
      <Txt v="label">Your company code:</Txt>
      <View style={s.row}>
        <Txt v="number" testID="new-success-code" style={s.grow}>
          {made.company_code}
        </Txt>
        <Press testID="new-success-copy" label="Copy company code" slop={4} glow={radius.pill} onPress={() => void copy()} style={[s.copy, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
          {copied ? <Check size={16} color={colors.teal} /> : <Copy size={16} color={colors.onSurface} />}
          <Txt v="label" testID="new-success-copy-label">
            {copied ? "Copied" : "Copy"}
          </Txt>
        </Press>
      </View>
      <Txt v="small" muted>
        Sign in with this code, your phone and PIN on the website and in the app.
      </Txt>
      <SendPill testID="new-success-go" label="Open Home" ready onPress={onGo} />
    </FormPane>
  );
}

const s = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: space.md },
  grow: { flex: 1 },
  copy: { height: 44, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: 6 },
});
