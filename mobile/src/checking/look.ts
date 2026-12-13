import {
  ArrowLeftRight,
  Banknote,
  BookOpen,
  FileCheck,
  HandCoins,
  Handshake,
  HardHat,
  Landmark,
  type LucideIcon,
  Percent,
  PiggyBank,
  ReceiptText,
  Route,
  Shield,
  Tractor,
  TrendingUp,
  Truck,
  Users,
  Wallet,
} from "lucide-react-native";

import type { Tone } from "@/src/theme";

const LOOKS: [prefix: string, icon: LucideIcon, tone: Tone][] = [
  ["challans", Truck, "teal"],
  ["bills", ReceiptText, "blue"],
  ["bill_withholding", Percent, "rose"],
  ["payments", Banknote, "green"],
  ["expenses", Wallet, "gold"],
  ["roznamcha", BookOpen, "gold"],
  ["govt_receipts", Landmark, "purple"],
  ["staff_advances", HandCoins, "rose"],
  ["salary", Users, "navy"],
  ["p2_", Handshake, "purple"],
  ["loan", PiggyBank, "gold"],
  ["fd_", Shield, "slate"],
  ["bg_", Shield, "slate"],
  ["other_income", TrendingUp, "green"],
  ["site_transfers", ArrowLeftRight, "teal"],
  ["labour", HardHat, "navy"],
  ["trip", Route, "blue"],
  ["kiraya", Tractor, "teal"],
];

export function lookOf(module: string): { Icon: LucideIcon; tone: Tone } {
  const hit = LOOKS.find(([prefix]) => module.startsWith(prefix));
  return hit ? { Icon: hit[1], tone: hit[2] } : { Icon: FileCheck, tone: "slate" };
}
