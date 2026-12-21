import { Pin, PinOff } from "@/src/icons";
import { useState } from "react";
import { ActivityIndicator, StyleSheet } from "react-native";

import { pinnedNow, Pop } from "@/src/delight/Pop";
import { isPinned, setPin, usePins } from "@/src/pins";
import { useShell } from "@/src/shell";
import { radius, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { toast } from "@/src/ui/Toast";

/** 5.6 §3: pin / unpin this report from its title bar. The new state shows only after the website answers `PUT /pins` (no optimistic flip);
 * a refusal (8 already, not allowed) shows the website's own line. Shown when the website sends `catalog.pinned` (5.6 and later). */
export function PinToggle({ id }: { id: string }) {
  const { colors } = useTheme();
  const { catalog } = useShell();
  const data = catalog.kind === "ok" ? catalog.data : null;
  const pins = usePins(data);
  const [busy, setBusy] = useState(false);
  if (!data || !pins) return null;
  const on = isPinned(pins, id);
  const flip = async () => {
    if (busy) return;
    setBusy(true);
    const line = await setPin(data, id, !on);
    setBusy(false);
    if (line) toast(line);
    else if (!on) pinnedNow(id); // Phase 81 REQ-1283: only after the website took the pin
  };
  const Icon = on ? PinOff : Pin;
  return (
    <Press
      testID="report-pin"
      label={on ? "Unpin from Home" : "Pin to Home"}
      state={{ selected: on, disabled: busy }}
      slop={6}
      onPress={() => void flip()}
      style={[s.pin, { backgroundColor: on ? colors.tileTeal : colors.bubble, borderColor: on ? colors.teal : colors.rim }]}
    >
      <Pop id={id} />
      {busy ? <ActivityIndicator testID="report-pin-busy" size="small" color={colors.teal} /> : <Icon size={17} color={colors.onSurface} />}
    </Press>
  );
}

const s = StyleSheet.create({
  pin: { width: 44, height: 44, alignItems: "center", justifyContent: "center", borderRadius: radius.pill, borderWidth: 1, flexShrink: 0 }, // 44 × 44: the touch size, round like the Files pill's ends
});
