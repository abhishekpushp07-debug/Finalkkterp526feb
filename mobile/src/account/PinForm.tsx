import { useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";

import { Field, full } from "@/src/auth/Field";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** `confirm`: the Owner's company close asks the company code typed again (the website's own form does the same). */
type Props = { testID: string; button: string; reason?: boolean; confirm?: string; onSend: (pin: string, reason: string, code: string) => Promise<string | null>; danger?: boolean };

/** D-52: PIN (+ reason) → the website; its refusal line (wrong PIN 403, closed account …) is shown exactly as sent. */
export function PinForm({ testID, button, reason, confirm, onSend, danger }: Props) {
  const { colors, tone } = useTheme();
  const [pin, setPin] = useState("");
  const [why, setWhy] = useState("");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [line, setLine] = useState<string | null>(null);
  const ready = full("pin", pin) && (!reason || why.trim().length > 0) && (!confirm || code.trim().toUpperCase() === confirm) && !busy;
  const send = async () => {
    setBusy(true);
    setLine(null);
    const refused = await onSend(pin, why, code.trim().toUpperCase());
    setBusy(false);
    setLine(refused);
    if (refused) setPin("");
  };
  return (
    <View style={s.form} testID={testID}>
      {reason ? <Field label="Kyun? (reason)" kind="text" value={why} onChange={setWhy} testID={`${testID}-reason`} /> : null}
      {confirm ? <Field label={`Pakka karne ke liye company code likhiye: ${confirm}`} kind="code" value={code} onChange={setCode} testID={`${testID}-code`} /> : null}
      <Field label="Aapka PIN" kind="pin" value={pin} onChange={setPin} testID={`${testID}-pin`} />
      {line ? (
        <Txt v="label" color={colors.roseInk} testID={`${testID}-line`}>
          {line}
        </Txt>
      ) : null}
      <Press
        testID={`${testID}-send`}
        state={{ disabled: !ready }}
        onPress={ready ? () => void send() : undefined}
        style={[s.send, { backgroundColor: danger ? colors.roseGlass : colors.bubble, borderColor: danger ? colors.roseRim : colors.bubbleRim }]}
      >
        {busy ? <ActivityIndicator color={colors.teal} /> : null}
        <Txt v="card" color={!ready ? colors.muted : danger ? tone.rose : colors.onSurface}>
          {button}
        </Txt>
      </Press>
    </View>
  );
}

const s = StyleSheet.create({
  form: { gap: space.md },
  send: { height: 50, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", gap: space.sm, alignItems: "center", justifyContent: "center" },
});
