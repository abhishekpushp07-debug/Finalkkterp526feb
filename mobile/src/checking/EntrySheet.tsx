import { useCallback, useEffect, useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";

import { ConfirmBox, DecisionBar, ReasonSheet } from "@/src/checking/DecisionBar";
import { freshKey } from "@/src/checking/decide";
import { EntryBody } from "@/src/checking/EntryBody";
import { StatusBadge } from "@/src/checking/EntryCard";
import { LateTag } from "@/src/checking/LateTag";
import { PhotoStrip, PhotoViewer } from "@/src/checking/Photos";
import { useOnline } from "@/src/checking/online";
import { useCountdown } from "@/src/checking/Ring";
import type { Card, Detail, Photo } from "@/src/checking/types";
import { useDecision } from "@/src/checking/useDecision";
import { DoneDrop } from "@/src/delight/Done";
import { call } from "@/src/door";
import { show } from "@/src/format";
import type { Load } from "@/src/shell";
import { space } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Problem } from "@/src/ui/Problem";
import { Sheet } from "@/src/ui/Sheet";
import { toast } from "@/src/ui/Toast";
import { Txt } from "@/src/ui/Txt";

type Props = { card: Card; onClose: () => void; onDecided: () => void };
type Ask = null | "confirm" | "flagged" | "rejected";

export function EntrySheet({ card, onClose, onDecided }: Props) {
  const [session] = useState(freshKey);
  const [opened, setOpened] = useState<Load<Detail>>({ kind: "loading" });
  const [left, start] = useCountdown();
  const [total, setTotal] = useState(0);
  const [ask, setAsk] = useState<Ask>(null);
  const [viewer, setViewer] = useState<{ photos: Photo[]; index: number } | null>(null);
  const online = useOnline();

  const open = useCallback(async () => {
    const a = await call<Detail>(`/checking/${card.module}/${card.id}/open`, { session_id: session });
    if (a.kind === "gone" || a.kind === "quiet") return;
    if (a.kind === "line") return setOpened(a.again ? { kind: "line", line: a.line } : { kind: "refused", line: a.line });
    setOpened({ kind: "ok", data: a.data, busy: false });
    setTotal(a.data.min_review_seconds ?? a.data.remaining_seconds ?? 0);
    start(a.data.remaining_seconds ?? 0);
  }, [card.module, card.id, session, start]);

  useEffect(() => {
    void open();
  }, [open]);

  const onWait = (seconds: number | undefined) => {
    if (seconds === undefined) return void open();
    setTotal(seconds);
    start(seconds);
  };
  // Phase 86 REQ-1383: ok → the liquid "done" + haptic, then the existing flow (website message, list re-read, next entry)
  const [done, setDone] = useState<string | null>(null);
  const decision = useDecision(card.module, card.id, setDone, onWait);
  const finish = useCallback(() => { toast(done ?? ""); onDecided(); onClose(); }, [done, onDecided, onClose]);

  const detail = opened.kind === "ok" ? opened.data : null;
  const decides = !!detail?.can_decide && !detail.read_only;
  const title = [card.type, card.number].filter(Boolean).join(" ");

  return (
    <View style={StyleSheet.absoluteFill}>
      <Sheet testID="entry-sheet" title={title} onClose={onClose} tall>
        <View style={s.fill}>
          <ScrollView contentContainerStyle={s.body} testID="entry-sheet-scroll">
            <View style={s.status}>
              <StatusBadge status={detail?.status ?? card.status} testID="entry-sheet-status" />
              <Txt v="small" muted style={s.grow} lines={2}>
                {[card.party, card.site].filter(Boolean).join(" · ")}
              </Txt>
              <Txt v="card" testID="entry-sheet-amount">
                {show(card.amount, "money2")}
              </Txt>
            </View>
            {card.late ? (
              <View style={s.late}>
                <LateTag late={card.late} testID="entry-sheet-late" />
              </View>
            ) : null}
            {opened.kind === "loading" ? <GlassCard testID="entry-sheet-loading" style={s.bone} /> : null}
            {opened.kind === "line" ? <Problem testID="entry-sheet-error" line={opened.line} onAgain={() => void open()} /> : null}
            {opened.kind === "refused" ? <Problem testID="entry-sheet-error" line={opened.line} /> : null}
            {detail ? <EntryBody detail={detail} testID="entry-sheet" /> : null}
            {detail?.photos ? <PhotoStrip path={detail.photos} reopen={open} onView={(photos, index) => setViewer({ photos, index })} /> : null}
          </ScrollView>
          {decides ? (
            <DecisionBar
              left={left}
              total={total}
              online={online}
              sending={decision.sending}
              errors={decision.errors}
              pending={decision.pending}
              onCheck={() => setAsk("confirm")}
              onFlag={() => setAsk("flagged")}
              onReject={() => setAsk("rejected")}
              onRetry={decision.retry}
            />
          ) : null}
        </View>
      </Sheet>
      {ask === "confirm" ? (
        <ConfirmBox
          onNo={() => setAsk(null)}
          onYes={() => {
            setAsk(null);
            decision.send("checked");
          }}
        />
      ) : null}
      {ask === "flagged" || ask === "rejected" ? (
        <ReasonSheet
          verdict={ask}
          onClose={() => setAsk(null)}
          onSend={(reason) => {
            setAsk(null);
            decision.send(ask, reason);
          }}
        />
      ) : null}
      {done !== null ? <DoneDrop onEnd={finish} /> : null}
      {viewer ? <PhotoViewer photos={viewer.photos} start={viewer.index} onClose={() => setViewer(null)} /> : null}
    </View>
  );
}

const s = StyleSheet.create({
  late: { flexDirection: "row", marginTop: -space.xs },
  fill: { flex: 1 },
  body: { paddingHorizontal: space.lg, paddingBottom: space.md, gap: space.md },
  status: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  bone: { height: 260 },
});
