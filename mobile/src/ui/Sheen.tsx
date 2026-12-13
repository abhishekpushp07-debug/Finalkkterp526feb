import { Lens } from "@/src/ui/glass/Lens";

/** The round icon bubble's glass: now the M-2 lens (clear, no refraction copy) — crescent specular, highlight blob, rim. */
export function Sheen({ size }: { size: number }) {
  return <Lens width={size} height={size} clear refract={false} />;
}
