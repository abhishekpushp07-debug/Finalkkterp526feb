import type { Report } from "@/src/pipeline";
import type { Params } from "@/src/report/types";

/**
 * D-31: switching "दिखाओ" views carries the chosen value of every filter whose key both views have (date range, sites…);
 * everything else (other filters, a level's own params) is left out, so the new view takes its own defaults.
 */
export function carry(from: Report | undefined, to: Report | undefined, params: Params): Params {
  const old = new Set((from?.filters ?? []).map((f) => f.key));
  const next = new Set((to?.filters ?? []).map((f) => f.key));
  return Object.fromEntries(Object.entries(params).filter(([k]) => old.has(k) && next.has(k)));
}

/** The chooser's chips: the report itself first (its own name), then its views in the website's order. */
export const chips = (report: Report, views: Report[]) => [{ key: report.id, label: report.name }, ...views.map((v) => ({ key: v.id, label: v.name }))];
