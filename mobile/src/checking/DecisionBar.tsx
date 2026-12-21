import { Check, Flag, RotateCw, WifiOff, X } from "@/src/icons";
import { useEffect, useState } from "react";
import { BackHandler, Pressable, StyleSheet, TextInput, View } from "react-native";
import Animated, { FadeIn, FadeOut } from "react-native-reanimated";

import { Ring } from "@/src/checking/Ring";
import { font, motion, radius, space, useTheme } from "@/src/theme";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

type BarProps = {
  left: number;
  total: number;
  online: boolean;
  sending: boolean;
  errors: string[];
  pending: boolean;
  onCheck: () => void;
  onFlag: () => void;
  onReject: () => void;
  onRetry: () => void;
};

export function DecisionBar({ left, total, online, sending, errors, pending, onCheck, onFlag, onReject, onRetry }: BarProps) {
  const { colors } = useTheme();
  const shut = !online || sending;
  const ready = left === 0 && !shut;
  return (
    <View style={s.bar} testID="decision-bar">
      {errors.length > 0 ? (
        <View testID="decision-errors" style={[s.errors, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim, borderTopColor: colors.rim, boxShadow: `0 0 18px ${colors.roseGlass}, 0 10px 22px -12px ${colors.roseRim}` }]}>
          {errors.map((line, i) => (
            <Txt key={`${i}-${line}`} v="label" color={colors.roseInk} testID={`decision-error-${i}`}>
              {line}
            </Txt>
          ))}
          {pending && online ? (
            <Press testID="decision-retry" onPress={onRetry} style={[s.retry, { borderColor: colors.roseRim, backgroundColor: colors.surfaceTertiary }]}>
              <RotateCw size={14} color={colors.onSurface} />
              <Txt v="label">Dobara bhejo</Txt>
            </Press>
          ) : null}
        </View>
      ) : null}
      {!online ? (
        <View testID="decision-offline" style={s.offline}>
          <WifiOff size={14} color={colors.muted} />
          <Txt v="label" muted>
            Internet nahi hai
          </Txt>
        </View>
      ) : null}
      <View style={s.row}>
        {/* Phase 35 P1: the Check pill squishes like the other liquid pills (Press: same testID, disabled while shut) */}
        <Press
          testID="decision-check"
          squish
          state={{ disabled: !ready }}
          onPress={ready ? onCheck : undefined}
          style={[
            s.check,
            ready
              ? { backgroundColor: colors.ringA, borderColor: colors.rim, boxShadow: `0 0 18px ${colors.bubbleGlow}, 0 6px 16px ${colors.bubbleSheenB}` }
              : { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 14px ${colors.bubbleGlow}` },
            shut && s.dim,
          ]}
        >
          {ready ? <LiquidFill round={26} /> : null}
          {left > 0 ? (
            <View style={s.ringBox}>
              <Ring left={left} total={total} testID="decision-ring" />
              <Txt v="caption" style={s.ringText} testID="decision-seconds">
                {String(left)}
              </Txt>
            </View>
          ) : (
            <View style={[s.tick, { backgroundColor: ready ? colors.teal : colors.ringTrack }]}>
              <Check size={16} color={colors.onBrand} />
            </View>
          )}
          <Txt v="card" color={ready ? colors.ink : colors.muted}>
            Check
          </Txt>
        </Press>
        <Press testID="decision-flag" state={{ disabled: shut }} onPress={shut ? undefined : onFlag} style={[s.side, { backgroundColor: colors.amberGlass, borderColor: colors.amberRim }, shut && s.dim]}>
          <Flag size={16} color={colors.amberInk} />
          <Txt v="label" color={colors.amberInk}>
            Flag
          </Txt>
        </Press>
        <Press testID="decision-reject" state={{ disabled: shut }} onPress={shut ? undefined : onReject} style={[s.side, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }, shut && s.dim]}>
          <X size={16} color={colors.roseInk} />
          <Txt v="label" color={colors.roseInk}>
            Reject
          </Txt>
        </Press>
      </View>
    </View>
  );
}

export function ConfirmBox({ onYes, onNo }: { onYes: () => void; onNo: () => void }) {
  const { colors, scheme } = useTheme();
  // Android Back closes this box first, before the entry sheet under it (REQ-216).
  useEffect(() => {
    const sub = BackHandler.addEventListener("hardwareBackPress", () => {
      onNo();
      return true;
    });
    return () => sub.remove();
  }, [onNo]);
  return (
    <Animated.View entering={FadeIn.duration(motion.fast)} exiting={FadeOut.duration(motion.fast)} style={[StyleSheet.absoluteFill, s.center, { backgroundColor: colors.scrim }]} testID="confirm-box">
      <Pressable style={StyleSheet.absoluteFill} onPress={onNo} testID="confirm-scrim" accessibilityLabel="Close" />
      <View
        style={[s.box, { backgroundColor: colors.sheet, borderColor: colors.rim, boxShadow: `0 0 24px ${colors.bubbleGlow}, 0 12px 30px ${scheme === "dark" ? "rgba(0,0,0,0.45)" : "rgba(15,39,51,0.16)"}` }]}
      >
        <Txt v="title" testID="confirm-title">
          Check this entry?
        </Txt>
        <View style={s.row}>
          <Press testID="confirm-no" onPress={onNo} style={[s.answer, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
            <Txt v="card">No</Txt>
          </Press>
          <Press testID="confirm-yes" onPress={onYes} style={[s.answer, { borderColor: colors.rim }]}>
            <LiquidFill round={24} />
            <Txt v="card" color={colors.ink}>
              Yes
            </Txt>
          </Press>
        </View>
      </View>
    </Animated.View>
  );
}

export function ReasonSheet({ verdict, onSend, onClose }: { verdict: "flagged" | "rejected"; onSend: (reason: string) => void; onClose: () => void }) {
  const { colors } = useTheme();
  const [text, setText] = useState("");
  const [empty, setEmpty] = useState(false);
  const flag = verdict === "flagged";
  const ink = flag ? colors.amberInk : colors.roseInk;
  const send = () => {
    const reason = text.trim();
    if (!reason) return setEmpty(true);
    onSend(reason);
  };
  return (
    <Sheet testID="reason-sheet" title={flag ? "Flag" : "Reject"} onClose={onClose}>
      <View style={s.reason}>
        <TextInput
          testID="reason-input"
          value={text}
          onChangeText={(t) => {
            setText(t);
            if (empty) setEmpty(false);
          }}
          placeholder="Reason"
          placeholderTextColor={colors.muted}
          multiline
          autoFocus
          style={[s.input, { color: colors.onSurface, backgroundColor: colors.surfaceTertiary, borderColor: empty ? colors.roseRim : colors.rim, fontFamily: font("Regular") }]}
        />
        {empty ? (
          <Txt v="label" color={colors.roseInk} testID="reason-error">
            Please add a reason
          </Txt>
        ) : null}
        <Press testID="reason-send" onPress={send} style={[s.send, { backgroundColor: flag ? colors.amberGlass : colors.roseGlass, borderColor: flag ? colors.amberRim : colors.roseRim }]}>
          {flag ? <Flag size={16} color={ink} /> : <X size={16} color={ink} />}
          <Txt v="card" color={ink}>
            {flag ? "Flag" : "Reject"}
          </Txt>
        </Press>
      </View>
    </Sheet>
  );
}

const s = StyleSheet.create({
  bar: { gap: space.sm, paddingHorizontal: space.lg, paddingTop: space.md },
  row: { flexDirection: "row", gap: space.sm },
  errors: { borderRadius: radius.md, borderWidth: 1, paddingVertical: space.md, paddingHorizontal: space.lg, gap: 4 }, // Phase 86: rose glass, website words unchanged
  retry: { flexDirection: "row", alignItems: "center", gap: 6, alignSelf: "flex-start", height: 48, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, marginTop: 4 },
  offline: { flexDirection: "row", alignItems: "center", gap: 6, justifyContent: "center" },
  check: { flex: 1.5, height: 52, borderRadius: 26, borderWidth: 1, overflow: "hidden", flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm },
  side: { flex: 1, height: 52, borderRadius: 26, borderWidth: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 6 },
  dim: { opacity: 0.5 },
  ringBox: { width: 30, height: 30, alignItems: "center", justifyContent: "center" },
  ringText: { position: "absolute", fontFamily: font("Bold") },
  tick: { width: 26, height: 26, borderRadius: 13, alignItems: "center", justifyContent: "center" },
  center: { alignItems: "center", justifyContent: "center", padding: space.xl },
  box: { width: "100%", maxWidth: 360, borderRadius: radius.lg, borderWidth: 1, padding: space.xl, gap: space.xl },
  answer: { flex: 1, height: 48, borderRadius: 24, borderWidth: 1, overflow: "hidden", alignItems: "center", justifyContent: "center" },
  reason: { paddingHorizontal: space.xl, gap: space.md },
  input: { minHeight: 96, borderRadius: radius.sm, borderWidth: 1, padding: space.md, fontSize: 15, textAlignVertical: "top", outlineWidth: 0 },
  send: { height: 50, borderRadius: 25, borderWidth: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm },
});
