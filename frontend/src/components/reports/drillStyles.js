// One look for every drill-down popup: wide sheet, bigger text, thick always-on scrollbars.
// Any grid row whose columns use --dd-no gets its first two cells frozen while scrolling sideways.
const share = col => (parseFloat(col?.width) || 20) / 10;

export const DRILL_GRID3 = 'var(--dd-no) minmax(var(--dd-first),1.4fr) repeat(3,minmax(var(--dd-col),1fr)) var(--dd-tag)';
export const DRILL_MIN3 = 'calc(var(--dd-no) + var(--dd-first) + 3 * var(--dd-col) + var(--dd-tag) + 28px)';
export const ddGrid = columns => `var(--dd-no) minmax(var(--dd-first),${share(columns[0])}fr) ${columns.slice(1).map(c => `minmax(var(--dd-col),${share(c)}fr)`).join(' ')}`;
export const ddMinWidth = columns => `calc(var(--dd-no) + var(--dd-first) + ${Math.max(columns.length - 1, 0)} * var(--dd-col) + 20px)`;

export const DRILL_CSS = `
@keyframes slideUp { from { transform: translateY(60px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
@keyframes spin { to { transform: rotate(360deg); } }
.dd-sheet { --dd-no: 46px; --dd-first: 250px; --dd-col: 150px; --dd-tag: 118px; --dd-view: calc(min(96vw, 1760px) - 14px);
  width: min(96vw, 1760px); min-height: min(72vh, 680px); max-height: 94vh; margin: 0 auto; background: #f8fafc; border-radius: 24px 24px 0 0;
  display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 -8px 48px rgba(0,0,0,0.22); animation: slideUp 0.28s cubic-bezier(.4,0,.2,1); outline: none; }
.dd-sheet.dd-read { --dd-view: calc(min(96vw, 1180px) - 14px); width: min(96vw, 1180px); }
.dd-panel { width: min(720px, 100vw); max-height: 82vh; margin: 0 auto; background: #fff; border-radius: 20px 20px 0 0; overflow: hidden;
  display: flex; flex-direction: column; animation: slideUp 0.22s cubic-bezier(.4,0,.2,1); }
.dd-scroll { flex: 1; min-height: 0; min-width: 0; overflow: auto; overflow-y: scroll; overscroll-behavior: contain; -webkit-overflow-scrolling: touch; }
.dd-scroll::-webkit-scrollbar { width: 14px; height: 14px; }
.dd-scroll::-webkit-scrollbar-track, .dd-scroll::-webkit-scrollbar-corner { background: #e2e8f0; }
.dd-scroll::-webkit-scrollbar-thumb { background: #64748b; border-radius: 8px; border: 3px solid #e2e8f0; }
.dd-scroll::-webkit-scrollbar-thumb:hover { background: #334155; }
@supports not selector(::-webkit-scrollbar) { .dd-scroll { scrollbar-width: auto; scrollbar-color: #64748b #e2e8f0; } }
.dd-body { padding: 14px 18px; }
.dd-min3 > * { min-width: ${DRILL_MIN3}; }
.dd-pin { position: sticky; left: 0; width: calc(var(--dd-view) - 36px); max-width: 100%; box-sizing: border-box; }
.dd-cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 460px), 1fr)); gap: 12px; align-items: start; }
.dd-two { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 440px), 1fr)); gap: 14px; align-items: start; }
.dd-hover:hover { filter: brightness(0.965); }
.dd-scroll [style*="--dd-no"] { column-gap: 0 !important; }
.dd-scroll [style*="--dd-no"] > :nth-child(-n+2) { position: sticky; z-index: 2; background: inherit; align-self: stretch; overflow-wrap: anywhere; }
.dd-scroll [style*="--dd-no"] > :nth-child(1) { left: 0; }
.dd-scroll [style*="--dd-no"] > :nth-child(2) { left: var(--dd-no); border-right: 1px solid rgba(15,23,42,0.08); }
.dd-table th { position: sticky; top: 0; z-index: 3; }
.dd-table th:first-child, .dd-table td:first-child { position: sticky; left: 0; z-index: 2; background: inherit; border-right: 1px solid rgba(15,23,42,0.08); }
.dd-table th:first-child { z-index: 4; }
@media (max-width: 640px) {
  .dd-sheet, .dd-sheet.dd-read { --dd-no: 30px; --dd-first: 132px; --dd-col: 120px; --dd-tag: 98px; --dd-view: calc(100vw - 14px);
    width: 100vw; height: 100dvh; max-height: 100dvh; min-height: 0; border-radius: 0; }
  .dd-body { padding: 10px; }
  .dd-pin { width: calc(var(--dd-view) - 20px); }
  .dd-panel { max-height: 90dvh; }
}
@media (prefers-reduced-motion: reduce) { .dd-sheet, .dd-panel { animation: none; } }
`;
