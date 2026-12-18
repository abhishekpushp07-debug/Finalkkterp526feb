import { ScrollView, StyleSheet, View } from "react-native";

import { useOpenOnce } from "@/src/openOnce";
import { type Catalog } from "@/src/pipeline";
import { shownStories } from "@/src/content";
import { useViewed } from "@/src/stories/viewed";
import { space, gutter } from "@/src/theme";
import { StoryRing } from "@/src/ui/StoryRing";

export function Stories({ catalog }: { catalog: Catalog }) {
  const push = useOpenOnce();
  const viewed = useViewed();
  return (
    <View style={s.bleed}>
      <ScrollView testID="stories-row" horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.row}>
        {shownStories(catalog).map(({ story }) => (
          <StoryRing key={story.key} testID={`story-${story.key}`} name={story.name} icon={story.icon} tone={story.tone} viewed={viewed.has(story.key)} onPress={() => push(`/story/${story.key}`)} />
        ))}
      </ScrollView>
    </View>
  );
}

const s = StyleSheet.create({
  bleed: { marginHorizontal: -gutter },
  row: { paddingHorizontal: gutter, gap: space.sm, paddingVertical: space.xs },
});
