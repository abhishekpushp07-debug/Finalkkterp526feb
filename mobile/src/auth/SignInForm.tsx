import { useState } from "react";
import { Keyboard } from "react-native";

import { Field, FormPane, full, Said, SendPill } from "@/src/auth/Field";
import { login } from "@/src/auth/client";

/** Pocket 4: company code + phone + PIN → the website login; a token opens Home (the session guard switches the screen). */
export function SignInForm({ onBlank }: { onBlank: () => void }) {
  const [code, setCode] = useState("");
  const [phone, setPhone] = useState("");
  const [pin, setPin] = useState("");
  const [busy, setBusy] = useState(false);
  const [line, setLine] = useState<string | null>(null);
  const ready = !busy && full("code", code) && full("phone", phone) && full("pin", pin);
  const go = async () => {
    Keyboard.dismiss();
    setBusy(true);
    setLine(null);
    const a = await login(code, phone, pin);
    if (a.kind === "ok") return;
    setPin("");
    setBusy(false);
    // 451 = the website's blank answer: no words, back to Darshan (D-20).
    if (a.status === 451) return onBlank();
    setLine(a.line);
  };
  return (
    <FormPane testID="welcome-signin-form">
      <Field testID="signin-code" label="Company code" kind="code" hint="AB1234" value={code} onChange={setCode} />
      <Field testID="signin-phone" label="Phone" kind="phone" hint="10 digits" value={phone} onChange={setPhone} />
      <Field testID="signin-pin" label="PIN" kind="pin" hint="4 digits" value={pin} onChange={setPin} />
      <Said testID="signin-line" line={line} />
      <SendPill testID="signin-send" label={busy ? "Signing in..." : "Sign in"} ready={ready} onPress={() => void go()} />
    </FormPane>
  );
}
