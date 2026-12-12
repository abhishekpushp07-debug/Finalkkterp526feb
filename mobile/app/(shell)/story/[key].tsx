import { useLocalSearchParams, useRouter } from "expo-router";
import { ChevronRight } from "lucide-react-native";
import { StyleSheet, View } from "react-native";

import { reportIndex, STORIES, storyReports } from "@/src/content";
import { useShell } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

export default function StoryPage() {
  const { key } = useLocalSearchParams<{ key: string }>();
  const router = useRouter();
  const { colors } = useTheme();
  const { catalog } = useShell();
  const story = STORIES.find((st) => st.key === key);
  const reports = story && catalog.kind === "ok" ? storyReports(story, catalog.data, reportIndex(catalog.data)) : [];
  const Icon = story?.icon;
  return (
    <Frame testID={`story-page-${key}`} title={story?.name ?? key} back>
      {reports.map((r) => (
        <Press key={r.id} testID={`story-report-${r.id}`} onPress={() => router.push(`/report/${r.id}`)}>
          <GlassCard style={s.row}>
            {Icon ? (
              <View style={[s.badge, { backgroundColor: colors.brandTertiary, borderColor: colors.rim }]}>
                <Icon size={18} color={colors.teal} strokeWidth={2} />
              </View>
            ) : null}
            <Txt v="card" style={s.grow}>
              {r.name}
            </Txt>
            <ChevronRight size={18} color={colors.muted} />
          </GlassCard>
        </Press>
      ))}
    </Frame>
  );
}

const s = StyleSheet.create({
  row: { minHeight: 60, paddingHorizontal: space.lg, paddingVertical: space.md, flexDirection: "row", alignItems: "center", gap: space.md },
  badge: { width: 34, height: 34, borderRadius: radius.sm, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  grow: { flex: 1 },
});
