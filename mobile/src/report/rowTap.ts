import { rowFacts } from "@/src/report/anatomy";
import { useDrill, useListed } from "@/src/report/drill";
import { openFacts } from "@/src/report/FactsSheet";
import { opensHere } from "@/src/report/route";
import type { Row, TableBlock } from "@/src/report/types";

/** Phase 66 on a table line (cards and Table view alike): the website open when it leads here (route.ts), else the facts sheet. */
export function useRowTap(table: TableBlock, row: Row, title: string) {
  const drill = useDrill();
  const listed = useListed();
  const open = opensHere(row._open, listed) ? row._open : null;
  const facts = () => openFacts(title || table.title || "", rowFacts(row, table.columns), drill);
  return { open, press: open ? () => drill(open) : facts, facts };
}
