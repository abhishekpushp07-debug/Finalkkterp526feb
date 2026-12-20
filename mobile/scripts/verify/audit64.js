// Phase 64 audit (test-side): what the app draws for each website card, measured in the page. Only the visible copy of a
// testID counts. A card is above the fold when its top is inside the screen (under the fold line). Lines = distinct line
// boxes of its text; figures = text pieces with a digit; colours = distinct text + card background colours above the fold.
({ tids, fold }) => {
  const vis = (tid) => [...document.querySelectorAll(`[data-testid="${tid}"]`)].find((e) => e.getClientRects().length && e.offsetParent !== null);
  const leaves = (el) => {
    const out = [];
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) if (w.currentNode.textContent.trim()) out.push(w.currentNode);
    return out;
  };
  const lines = (nodes) => {
    const tops = new Set();
    for (const n of nodes) {
      const r = document.createRange();
      r.selectNodeContents(n);
      for (const b of r.getClientRects()) if (b.width > 1) tops.add(Math.round(b.top / 6));
    }
    return tops.size;
  };
  const cols = new Set();
  const cards = [];
  for (const tid of tids) {
    const el = vis(tid);
    if (!el) continue;
    const box = el.getBoundingClientRect();
    if (box.top >= fold || box.bottom <= 0) continue;
    const nodes = leaves(el);
    for (const n of nodes) cols.add(getComputedStyle(n.parentElement).color);
    const bg = getComputedStyle(el).backgroundColor;
    if (bg && bg !== "rgba(0, 0, 0, 0)") cols.add(bg);
    cards.push({ tid, top: Math.round(box.top), lines: lines(nodes), figures: nodes.filter((n) => /\d/.test(n.textContent)).length });
  }
  const top = document.querySelector('[data-testid="report-name"]');
  return { above: cards, colours: cols.size, title: top ? top.innerText : null, url: location.pathname };
};
