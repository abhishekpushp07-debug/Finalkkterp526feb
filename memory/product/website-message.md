# Website agent ke liye message (owner jab chahe bhej de)

> "धर्म" app (guide 5.0.1, pipeline `owner-app/v1`) ki testing me preview test website (ST7301 / WA2606) par yeh cheezein mili. App ne inme se kuch nahi badla — sab website / pipeline ki taraf ki hain. Har line ke saath report id / pata diya hai. Theek karke guide version badha dena; app `/version` se milaan karega.
>
> 1. `/version` me company ka naam nahi aata — non-owner ke Home par sirf uska naam dikhta hai. Company name `/version` me de do.
> 2. register.bills, register.challans, register.payments, register.other-income, outstanding.payables: `page.search` aata hai par `q` bhejne par 400 "Unknown filter for this report: q". Ya `q` chalao, ya `page.search` mat bhejo.
> 3. quick.people.transactions: 400 "Select a party type or up to 200 parties…" aata hai, par /catalog me filter `required` nahi hai.
> 4. current-status.entries ki rows me `_open` nahi — Entry level tak nahi pahunch sakte.
> 5. Company Report → Site → "Bill Value" tile ke `open` me site param nahi — agla level poori company ka figure dikhata hai.
> 6. Checking entry facts (salary payment, other income; Created at / Updated at / Last opened at) `kind` ke bina text me aate hain — raw timestamp / bina format ka amount dikhta hai.
> 7. Checking `search` entry number se match nahi karta (search=OI00071 → 1,652 entries).
> 8. Checking type lists capped lagti hain (Bill 500 vs chip 542; kai types theek 200 par rukte hain).
> 9. Salary slip Checking cards me `amount: null`.
> 10. Checking `types` chip counts site / date filter ko nahi maante.
> 11. Checker ko `/lists/sites` aur `/reports/checking` par 403 — uske Checking filter me Sites row nahi ban sakti.
> 12. P2 Deal Summary answer ka `title` party ka naam hai ("TEST P9 P2 Supplier") — kya yahi chahiye?
> 13. Universal book compare refusal: "This report could not be read: Comparison needs a From and a To date" — book maker par ajeeb padhta hai; seedha line do.
> 14. Tile label "Total expense excl suppl" server se hi kata hua aata hai.
> 15. Site Supervisor ke paas ST7301 me `masters.site_party_mapping.view` nahi — "sirf apni sites" test nahi ho saka (test right de do).
> 16. Master save refusal sirf "Field required" — field ka naam nahi aata.
> 17. Unit type aur Relationship ke liye /masters choices nahi deta.
> 18. Category Kharch entry row `/roznamcha/ledger/<id>` kholti hai → 404.
> 19. Wallet ledger aur Staff ledger apne hi default filter par 400 (`/check` ok=false); Checker ko wahan 403 ki jagah 400.
> 20. Salary slip photos ka link 400 deta hai.
> 21. Party bank accounts aur kuch masters ki test rows delete / band nahi ho saktin — test company saaf karne ka koi tareeka do (sirf test companies ke liye).
> 22. Preview test website tab band hote hi so jaati hai — app testing ke liye use jaagta rakhne ka intezaam ho sake to batao.
