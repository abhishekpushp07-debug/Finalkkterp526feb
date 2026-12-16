import { useState } from "react";
import { Keyboard } from "react-native";

import { signupEmployee } from "@/src/auth/client";
import { Field, FormPane, full, Said, SendPill } from "@/src/auth/Field";
import { Txt } from "@/src/ui/Txt";
import { BRAND } from "@/src/brand";

/** Pocket 6: a join request on the website; the person waits for the Owner's approval there, then signs in. */
export function JoinForm({ onDone }: { onDone: () => void }) {
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [pin, setPin] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [line, setLine] = useState<string | null>(null);
  const [sent, setSent] = useState(false);
  const ready = !busy && full("code", code) && full("text", name) && full("phone", phone) && full("pin", pin) && full("pin", confirm);
  const go = async () => {
    Keyboard.dismiss();
    setBusy(true);
    setLine(null);
    const a = await signupEmployee({ code, name, phone, pin, confirm });
    setBusy(false);
    if (a.kind === "ok") {
      setPin("");
      setConfirm("");
      return setSent(true);
    }
    if (a.status === 451) return onDone();
    setLine(a.line);
  };
  if (sent)
    return (
      <FormPane testID="join-success">
        <Txt v="card" testID="join-success-line">
          Request sent — the Owner approves it on the website
        </Txt>
        <SendPill testID="join-success-done" label={BRAND.words.backToFront} ready onPress={onDone} />
      </FormPane>
    );
  return (
    <FormPane testID="welcome-join-form">
      <Field testID="join-code" label="Company code" kind="code" hint="AB1234" value={code} onChange={setCode} />
      <Field testID="join-name" label="Your name" kind="text" value={name} onChange={setName} />
      <Field testID="join-phone" label="Phone" kind="phone" hint="10 digits" value={phone} onChange={setPhone} />
      <Field testID="join-pin" label="PIN" kind="pin" hint="4 digits" value={pin} onChange={setPin} />
      <Field testID="join-pin-confirm" label="Confirm PIN" kind="pin" hint="4 digits again" value={confirm} onChange={setConfirm} />
      <Said testID="join-line" line={line} />
      <SendPill testID="join-send" label={busy ? "Sending..." : "Send request"} ready={ready} onPress={() => void go()} />
    </FormPane>
  );
}
