import { useRouter } from "expo-router";
import { ScrollView, StyleSheet, View } from "react-native";

import { type Catalog } from "@/src/pipeline";
import { reportIndex, STORIES, storyReports } from "@/src/content";
import { space } from "@/src/theme";
import { StoryRing } from "@/src/ui/StoryRing";

export function Stories({ catalog }: { catalog: Catalog }) {
  const router = useRouter();
  const index = reportIndex(catalog);
  const shown = STORIES.filter((st) => storyReports(st, catalog, index).length > 0);
  return (
    <View style={s.bleed}>
      <ScrollView testID="stories-row" horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.row}>
        {shown.map((st) => (
          <StoryRing key={st.key} testID={`story-${st.key}`} name={st.name} icon={st.icon} onPress={() => router.push(`/story/${st.key}`)} />
        ))}
      </ScrollView>
    </View>
  );
}

const s = StyleSheet.create({
  bleed: { marginHorizontal: -space.lg },
  row: { paddingHorizontal: space.lg, gap: space.xs },
});
