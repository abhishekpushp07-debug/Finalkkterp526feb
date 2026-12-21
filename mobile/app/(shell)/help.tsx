import { useState } from "react";
import { StyleSheet, View } from "react-native";

import { HELP } from "@/src/help/cards";
import { HelpArt } from "@/src/help/HelpArt";
import { WhatsNewSheet } from "@/src/help/WhatsNew";
import { ChevronRight, Sparkles } from "@/src/icons";
import { radius, space, useTheme } from "@/src/theme";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { ToneBubble } from "@/src/ui/ToneBubble";
import { Txt } from "@/src/ui/Txt";

/** Phase 85 REQ-1360: Settings → "Madad · App kaise chalayein" — one glass card per power, a tiny drawing each. */
export default function Help() {
  const { colors } = useTheme();
  const [news, setNews] = useState(false);
  return (
    <View style={s.root}>
      <Frame testID="help" title="Madad · App kaise chalayein" back>
        <Press testID="help-whats-new" glow={radius.md} onPress={() => setNews(true)}>
          <GlassCard style={[s.card, s.row]}>
            <ToneBubble icon={Sparkles} tone="teal" size={36} shadow={false} />
            <Txt v="card" style={s.grow}>
              Naya kya hai
            </Txt>
            <ChevronRight size={18} color={colors.muted} />
          </GlassCard>
        </Press>
        {HELP.map((card) => (
          <GlassCard key={card.key} testID={`help-card-${card.key}`} style={[s.card, s.row]}>
            <HelpArt card={card} />
            <View style={s.grow}>
              <Txt v="card" testID={`help-card-${card.key}-title`}>
                {card.title}
              </Txt>
              <Txt v="small" muted>
                {card.body}
              </Txt>
            </View>
          </GlassCard>
        ))}
      </Frame>
      {news ? <WhatsNewSheet onClose={() => setNews(false)} /> : null}
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1 },
  card: { padding: space.lg },
  row: { flexDirection: "row", alignItems: "center", gap: space.lg },
  grow: { flex: 1, gap: space.xs },
});
