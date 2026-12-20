import type { Tone } from "@/src/theme";

/** Phase 79: liquid colours per palette tone — [surface (bright), bottom (deep)], the same in both themes (refs 2 / 3). */
export const toneDeep: Record<Tone, [string, string]> = {
  navy: ["#5B8BE6", "#1E3A7F"],
  teal: ["#2FC4B4", "#0A6A61"],
  blue: ["#45AEF7", "#1D5FB8"],
  green: ["#3CCB7F", "#187243"],
  purple: ["#A083F0", "#5B3BA3"],
  rose: ["#EE5B77", "#9E2440"],
  gold: ["#F0BB45", "#8A5A0C"],
  slate: ["#8AA2B3", "#3F5363"],
};

/** Phase 79 REQ-1242: glossy pill fills [top, bottom] — deep enough for white words at ≥ 4.5:1 over the whole pill. */
export const pillDeep: Record<Tone, [string, string]> = {
  navy: ["#2F55A8", "#1A2F66"],
  teal: ["#0E7F74", "#064A43"],
  blue: ["#1F6FC2", "#123F7A"],
  green: ["#1B7E4A", "#0E4A2A"],
  purple: ["#6E4CC2", "#432A85"],
  rose: ["#C8304F", "#8A1A33"],
  gold: ["#99650C", "#5E3D06"],
  slate: ["#4D6272", "#2C3B47"],
};
