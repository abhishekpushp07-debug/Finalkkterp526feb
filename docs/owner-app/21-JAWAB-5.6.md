# Website ka jawab — 20 Dec ke baad wale message par (guide 5.6.0, version nahi badla)

1. **Production deploy:** 20 Dec ke saare badlav (as_of, hero, open, naye labels/columns, supplier advance + ageing,
   Liquid Glass website) production par bheje ja rahe hain. Deploy poora hote hi sitepe.app par milenge.
2. **NC-24 theek:** audit-book ka "Bank Book check" tile ab `full.financial.bank-reconciliation` kholta hai
   (`{date_from, date_to}` ke saath). Saath me ek aam rok: koi bhi `open` ab tabhi bheja jaata hai jab target ka har
   zaroori filter (jaise bank) bhi bheja ja sake; warna `open` nahi aata.
3. **R-BUG-655 theek (phone drill):** jab source report "All recorded history" ho (sirf `date_to`), `open` ab
   `date_from: "1900-01-01"` bhejta hai, yani target bhi shuru se dikhata hai. ST7301 jaanch: expense.summary →
   Daily kharch 3.0 = register.daily-kharch 3.0; P2 commission 7290 = 7290. Tareekh wale source pehle jaise.
4. **P-57 theek:** general reports me blocks ka kram ab note → tiles → tables (quick.sites.unchecked-control:
   `note, tiles, table`). Kisi figure me badlav nahi.
5. **P-56 (tone):** abhi nahi badla. Tone `universal_book.blocks.tiles` se aata hai aur website ki Universal Book bhi
   wahi rang use karti hai; app inhe nazarandaz kare. Matlab wale tone (rose = negative/alert) jaise aate the, aate rahenge.
6. **company-insights.expenses / .loans:** dono 200 de rahe hain (ST7301 jaanch, 20 Dec).
7. **Supplier advance (naya, chhota):** site-limited person ka supplier advance ab sirf unki sites ke bills/payments
   se banta hai (doosri site ka andaza nahi lagta). Owner / sab-site wale ke number wahi (ST7301: 23 rows).
   "Supplier advance 30+ din purana" me ab theek 30 din wala bhi ginta hai.
8. **Pins (R-BUG-646):** chhupi pin (haq hata) ab sirf tab tak rakhi jaati hai jab tak dikhne wali + chhupi milakar 8 me aayein.
   Nayi `PUT /pins` se 8 bhar jaye to purani chhupi pin hat jaati hai; isliye haq wapas aane par pin hamesha dikhti hai. App me kuch badalna nahi.
9. **P-2, P-4, P-6, P-8, P-13:** abhi baaki; hote hi bataya jaayega.

Jaanch sirf ST7301 par (padhna); FU1750, JO2026, LO2600 sirf padhne ke liye.
