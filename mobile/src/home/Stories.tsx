import { useRouter } from "expo-router";
import { ScrollView, StyleSheet, View } from "react-native";

import { type Catalog } from "@/src/pipeline";
import { shownStories } from "@/src/content";
import { useViewed } from "@/src/stories/viewed";
import { space } from "@/src/theme";
import { StoryRing } from "@/src/ui/StoryRing";

export function Stories({ catalog }: { catalog: Catalog }) {
  const router = useRouter();
  const viewed = useViewed();
  return (
    <View style={s.bleed}>
      <ScrollView testID="stories-row" horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.row}>
        {shownStories(catalog).map(({ story }) => (
          <StoryRing key={story.key} testID={`story-${story.key}`} name={story.name} icon={story.icon} tone={story.tone} viewed={viewed.has(story.key)} onPress={() => router.push(`/story/${story.key}`)} />
        ))}
      </ScrollView>
    </View>
  );
}

const s = StyleSheet.create({
  bleed: { marginHorizontal: -space.lg },
  row: { paddingHorizontal: space.lg, gap: space.xs, paddingVertical: space.xs },
});
