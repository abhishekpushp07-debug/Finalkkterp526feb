import {
  BookMarked,
  Building2,
  Drill,
  FolderKanban,
  Hash,
  HardHat,
  Landmark,
  Link2,
  type LucideIcon,
  MapPin,
  Package,
  Ruler,
  Shovel,
  Tag,
  Truck,
  Users,
  Wallet,
  Wrench,
} from "lucide-react-native";

import type { Tone } from "@/src/theme";

/** Each master's own tone icon (look only; the list order stays the pipeline's). */
const LOOKS: Record<string, [LucideIcon, Tone]> = {
  unit: [Ruler, "teal"],
  "item-category": [Tag, "purple"],
  service: [Wrench, "blue"],
  item: [Package, "gold"],
  party: [Users, "green"],
  "kharch-category": [Wallet, "rose"],
  vehicle: [Truck, "navy"],
  "labour-category": [HardHat, "gold"],
  equipment: [Drill, "slate"],
  "hsn-code": [Hash, "slate"],
  "bg-purpose": [BookMarked, "purple"],
  "site-work": [Shovel, "teal"],
  "client-company": [Building2, "blue"],
  project: [FolderKanban, "navy"],
  site: [MapPin, "green"],
  "bank-account": [Landmark, "blue"],
  "site-party": [Link2, "rose"],
};

export function masterLook(key: string): { Icon: LucideIcon; tone: Tone } {
  const hit = LOOKS[key];
  return hit ? { Icon: hit[0], tone: hit[1] } : { Icon: Tag, tone: "slate" };
}
