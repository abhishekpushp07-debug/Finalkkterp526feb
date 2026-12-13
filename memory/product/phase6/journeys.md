# Phase 6 journeys — Books

Setup as Phase 1. Owner unless said. Book jobs count against the owner's 3 kept books (website keeps 3; the 4th removes the oldest) — make at most 2 books per run.

- id: JRN-92
  steps: Home → Books → "Finance" tab (or any) → Open book.
  expected: Book maker opens with that book's chapters on as glowing chips; rows for sites, parties, items, period, compare, unit with catalog defaults; an estimate card (pages · sites · parties · items · period).
- id: JRN-93
  steps: Pick 1 site and only 3 chapters; watch the estimate.
  expected: Estimate refreshes after the change with smaller pages / sites; request body = empty_state + those picks only.
- id: JRN-94
  steps: Choose compare "custom" with one date missing, tap Prepare; then fill both dates.
  expected: Prepare is blocked until both dates exist (or the pipeline's 400 line shows); with both, the job starts.
- id: JRN-95
  steps: Tap Prepare and wait.
  expected: Liquid progress with the job's step text, polling every 1.5 s; when done the outline shows chapters with titles and page counts.
- id: JRN-96
  steps: Open a chapter; open one with pages and go to page 2 and back.
  expected: Chapter drawn by the same renderer (tiles, tables…); page n of m pager uses chapters/{key}/page?index=N.
- id: JRN-97
  steps: Tap book PDF, then Excel.
  expected: "Ban raha hai..." while the job runs (POST every 2 s), then a download / share; no file left after.
- id: JRN-98
  steps: Tap a saved view chip (if the website has one).
  expected: A book is prepared with that view's state unchanged.
- id: JRN-99
  steps: Tap a monthly book (if any).
  expected: Opens straight to its outline by job id.
- id: JRN-100
  steps: Intercept a book GET with 404 {"detail":"This book is no longer kept. Prepare it again."}; intercept Prepare with 429.
  expected: The 404 line with "Prepare again"; the 429 line with a later retry; no crash.
- id: JRN-101
  steps: Open each Other books chip: Dues & Advance, Bank Book (pick a bank), Cash Day Book, Individual Ledger (pick a party), Loan & Interest (scroll for cursor), Audit (page one table).
  expected: Each renders with its required picker / paging; 0 blank screens.
- id: JRN-102
  steps: Open Subcontractor Report → a contractor with a `file` block → tap its PDF.
  expected: The PDF downloads / shares; nothing kept.
- id: JRN-103
  steps: As the Site Supervisor open Home Books.
  expected: No Universal tabs; only his available other books.
- id: JRN-104
  steps: View the book maker, progress, outline and a chapter in Light and Dark.
  expected: Premium liquid-glass book feel; readable; nothing clipped. (human)
