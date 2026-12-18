import Svg, { Circle, Path, Rect } from "react-native-svg";

import { BRAND } from "@/src/brand";
import { useTheme } from "@/src/theme";

/**
 * Phase 58 D-61: one illustration style for empty and error states, line art at one stroke (1.75). Dharm: a lotus
 * (empty) and a diya lamp (error); ContractPe: neutral shapes. Decorative only (no words, hidden from readers).
 */
export function Illustration({ kind, size = 64 }: { kind: "empty" | "error"; size?: number }) {
  const { colors } = useTheme();
  const ink = { stroke: colors.teal, strokeWidth: 1.75, fill: "none", strokeLinecap: "round", strokeLinejoin: "round" } as const;
  const soft = { stroke: colors.sky, strokeWidth: 1.75, fill: "none", strokeLinecap: "round", strokeLinejoin: "round" } as const;
  return (
    <Svg width={size} height={size} viewBox="0 0 64 64">
      <Circle cx={32} cy={32} r={30} fill={colors.brandTertiary} />
      {BRAND.art === "lotus" ? (kind === "empty" ? <Lotus ink={ink} soft={soft} /> : <Diya ink={ink} soft={soft} />) : kind === "empty" ? <Shapes ink={ink} soft={soft} /> : <Tilt ink={ink} soft={soft} />}
    </Svg>
  );
}

type Ink = { ink: object; soft: object };

const Lotus = ({ ink, soft }: Ink) => (
  <>
    <Path d="M32 18c-5 6-5 14 0 22 5-8 5-16 0-22z" {...ink} />
    <Path d="M30 40c-7-2-12-8-13-15 6 0 11 4 13 9" {...ink} />
    <Path d="M34 40c7-2 12-8 13-15-6 0-11 4-13 9" {...ink} />
    <Path d="M18 44c9 3 19 3 28 0" {...soft} />
  </>
);

const Diya = ({ ink, soft }: Ink) => (
  <>
    <Path d="M32 16c-3 4-4 7-2 10 1 2 3 2 4 0 2-3 1-6-2-10z" {...soft} />
    <Path d="M16 34h32c-2 8-8 12-16 12s-14-4-16-12z" {...ink} />
    <Path d="M28 46l-2 4h12l-2-4" {...ink} />
  </>
);

const Shapes = ({ ink, soft }: Ink) => (
  <>
    <Rect x={18} y={22} width={18} height={18} rx={4} {...ink} />
    <Circle cx={40} cy={36} r={8} {...soft} />
  </>
);

const Tilt = ({ ink, soft }: Ink) => (
  <>
    <Path d="M32 18l14 26H18z" {...ink} />
    <Path d="M32 28v7M32 39v1" {...soft} />
  </>
);
