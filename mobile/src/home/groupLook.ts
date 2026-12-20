import { FileText, LayoutList, type LucideIcon } from "@/src/icons";

import { GRID, STORIES } from "@/src/content";
import type { Tone } from "@/src/theme";

/** Phase 79: the group palette in its fixed order (a group with no Home tile / story of its own takes the next one). */
const PALETTE: Tone[] = ["teal", "blue", "purple", "gold", "green", "rose", "navy", "slate"];

/** The existing icon for a report: its Home tile's, else its story's, else the plain report icon. */
export function iconOf(id: string | null): LucideIcon {
  if (!id) return FileText;
  return GRID.find((g) => g.id === id)?.icon ?? STORIES.find((s) => s.ids.includes(id))?.icon ?? FileText;
}

/** Phase 79 REQ-1243: a report group's orb colour + icon — from the Home tile or story that owns one of its reports or the group itself. */
export function groupLook(key: string, at: number, ids: (string | null)[]): { tone: Tone; icon: LucideIcon } {
  const tile = GRID.find((g) => ids.includes(g.id));
  if (tile) return { tone: tile.tone, icon: tile.icon };
  const story = STORIES.find((s) => s.groups.some((g) => key.endsWith(`-${g}`)) || ids.some((id) => id !== null && s.ids.includes(id)));
  return story ? { tone: story.tone, icon: story.icon } : { tone: PALETTE[at % PALETTE.length], icon: LayoutList };
}
