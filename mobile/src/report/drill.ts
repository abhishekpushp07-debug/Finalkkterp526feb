import { useRouter } from "expo-router";
import { createContext, useCallback, useContext } from "react";

import { NOT_ON_PHONE, targetOf } from "@/src/report/route";
import { toast } from "@/src/ui/Toast";

type Drill = (open: unknown, replace?: boolean) => void;
const DrillContext = createContext<Drill>(() => undefined);

/** Phase 66: every website `open` kind (route.ts); an unknown one says so and stays (REQ-982). Params as sent (D-31). */
export function useMakeDrill(depth: number, listed: (id: string) => boolean = () => true): Drill {
  const router = useRouter();
  return useCallback(
    (open: unknown, replace = false) => {
      const t = targetOf(open, listed);
      if (t.kind === "unknown") return toast(NOT_ON_PHONE);
      if (t.kind === "master") return router.push({ pathname: "/master/[key]", params: { key: t.key } });
      if (t.kind !== "report") return router.push({ pathname: "/entry", params: { path: t.path, title: t.title ?? "" } });
      const to = { pathname: "/report/[id]" as const, params: { id: t.report, p: JSON.stringify(t.params), d: String(depth + 1) } };
      if (replace && depth > 0) router.replace(to);
      else router.push(to);
    },
    [router, depth, listed],
  );
}

export const DrillProvider = DrillContext.Provider;
export const useDrill = () => useContext(DrillContext);

const ListedContext = createContext<(id: string) => boolean>(() => true); // Phase 61: may a card open this report? (catalog-listed only)
export const ListedProvider = ListedContext.Provider;
export const useListed = () => useContext(ListedContext);
