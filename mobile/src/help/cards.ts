import { BRAND } from "@/src/brand";
import {
  ArrowLeftRight,
  BookMarked,
  ChevronLeft,
  ChevronRight,
  CircleCheck,
  FileDown,
  LayoutList,
  ListChecks,
  Lock,
  type LucideIcon,
  Pin,
  Route,
  SlidersHorizontal,
  Sparkles,
  WifiOff,
} from "@/src/icons";
import type { Tone } from "@/src/theme";

/** Where the feature sits on the tiny screen drawing (HelpArt): top row, a card, the card's right edge, the bottom. */
export type Spot = "top" | "card" | "edge" | "bottom" | "full";

export type HelpCard = { key: string; title: string; body: string; icon: LucideIcon; tone: Tone; spot: Spot; darshan?: boolean };

/**
 * Phase 85 REQ-1360: one owner-facing power per card, plain Hindi-English. The Darshan card is the brand's hidden door:
 * it exists only for a brand with Darshan (REQ-1364) and only here, after sign-in (REQ-1363).
 */
const ALL: HelpCard[] = [
  { key: "darshan", darshan: true, icon: Sparkles, tone: "gold", spot: "full", title: "Darshan — 2 second rakhiye", body: "Pehli screen ki photo pe ungli 2 second rakhe rahiye — PIN keypad khulta hai. Yeh raasta sirf aap jaante hain; kisi ko batana zaroori nahi." },
  { key: "card-tap", icon: LayoutList, tone: "teal", spot: "card", title: "Card tap = saare figures", body: "Kisi bhi card ya line ko tap kariye — uske saare figures ek sheet mein khulte hain. Figure lamba dabaye to copy ho jaata hai." },
  { key: "chevron", icon: ChevronRight, tone: "blue", spot: "edge", title: "› matlab aage khulega", body: "Jis card pe › ka nishaan hai, tap karne pe uski poori report khulti hai. Back se wapas wahi jagah." },
  { key: "pin", icon: Pin, tone: "rose", spot: "top", title: "Report ko Home pe pin", body: "Report ke upar pin dabaiye — woh Home ke Pinned mein aa jaati hai. Dobara dabaye to hat jaati hai." },
  { key: "files", icon: FileDown, tone: "green", spot: "top", title: "Excel / PDF file", body: "File chip dabaiye — website wali file banti hai. Android pe \"Downloads me rakho\" ya \"Share karo\" chuniye." },
  { key: "chips", icon: SlidersHorizontal, tone: "purple", spot: "top", title: "Filter chips aur ×", body: "Upar ke chips batate hain kaunse filter lage hain. Chip tap = badlo, × = hatao. Filters button mein saare filter." },
  { key: "hisse", icon: BookMarked, tone: "navy", spot: "top", title: "Hisse — seedha us hisse pe", body: "Lambi report mein Hisse ke chips aate hain. Tap kariye — report seedha us hisse pe pahunch jaati hai." },
  { key: "table", icon: ArrowLeftRight, tone: "teal", spot: "card", title: "Cards | Table", body: "Table dabaiye — saari lines ek table mein, bagal mein khiskaiye. Cards dabaiye to wapas cards." },
  { key: "dikhao", icon: Route, tone: "blue", spot: "top", title: "दिखाओ — ek report, kai nazariye", body: "दिखाओ ke chips se wahi report doosre roop mein dekhiye, jaise Site Performance ya Project Overview." },
  { key: "check-all", icon: CircleCheck, tone: "green", spot: "top", title: "Check everything", body: "All Reports mein \"Check everything\" dabaiye — website saari reports jaanch kar batati hai sab theek hai ya kahan farak hai." },
  { key: "checking", icon: ListChecks, tone: "purple", spot: "bottom", title: "Checking tab", body: "Jo entries check honi baaki hain, sab yahan. Bill / Challan / Payment chips se chhaantiye; card tap = poori entry." },
  { key: "lock", icon: Lock, tone: "navy", spot: "full", title: "2 minute baad lock, PIN se wapas", body: "App 2 minute peeche rahe to apne aap lock. PIN daaliye — wahi screen, wahi jagah wapas." },
  { key: "back", icon: ChevronLeft, tone: "slate", spot: "top", title: "Back ka matlab", body: "Back = ek kadam peeche. Sheet khuli ho to pehle sheet band. Home pe Back = \"App band karein?\" ka sawaal." },
  { key: "offline", icon: WifiOff, tone: "gold", spot: "top", title: "\"Internet nahi hai\" patti", body: "Net jaaye to upar patti aati hai; jo dikh raha hai woh rehta hai. Net aate hi app khud naya padh leta hai." },
];

/** The cards this brand shows (ContractPe: no Darshan / deity card). */
export const HELP: HelpCard[] = ALL.filter((c) => !c.darshan || BRAND.darshan);

/** Q-1360: every owner-facing power named in the Phase 85 goal has a card (Darshan only where the brand has it). */
export const MUST = ["darshan", "card-tap", "chevron", "pin", "files", "chips", "hisse", "table", "dikhao", "check-all", "checking", "lock", "back", "offline"];
