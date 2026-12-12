# Stock Ledger

_App Phase 0 · Gold (reports & books) · Stock aur kaam_

## 1. Kahan hai
Home → Stock aur kaam · `/inventory/ledger` · website par: /inventory/stock-ledger

## 2. Mission
Har item ka aana (GRN, transfer in), jaana (consumed, transfer out) aur bacha: item-wise aur line-wise.

## 3. Intention
Har item ka aana (GRN, transfer in), jaana (consumed, transfer out) aur bacha: item-wise aur line-wise.

## 4. Screenshots
![website laptop](../shots/stock-ledger-laptop.jpg)
![website phone](../shots/stock-ledger-phone.jpg)
**App look — design target: aisa banana hai (test company ke asli pipeline jawab se bana namoona; bana hua app nahi):**
![app look](../looks/stock-ledger.jpg)

## 5. Definitions
- **Kaise padhein** — Opening + In − Out = Closing (har item). Balance = us item ka chalta bacha (website jaisa).
- **Items** — Screen ka figure · ST7301: 245
- **Entries** — Screen ka figure · ST7301: 568
- **In** — Screen ka figure · ST7301: 28,849
- **Out** — Screen ka figure · ST7301: 253
- **Value** — Screen ka figure · ST7301: ₹78,71,209.89
- **Table: Item-wise: aaya, gaya, bacha (100)** — Columns: Item, Unit, Opening, In, Out, Closing (bacha), Aaj ka stock
- **Table: Ledger (568)** — Columns: Date, Item, Type, Ref No, Site, In, Out, Rate, Balance
- **Filter: Items** — Khaali = sab items.
- **Filter: Sites** — Koi site na chuno = aapki sab sites (website jaisa).
- **Filter: From** — Khaali = shuru se.
- **Filter: To** — Khaali = aaj.
- **Filter: Type** — Khaali = sab.

## 6. Example
> Test company ST7301 · period report ka apna period · Items: Sab; Sites: Sab; Type: Sab
> Owner Home → 'Stock Ledger' kholta hai (pipeline `GET /api/owner-app/v1/reports/stock-ledger`).
> Screen par: Items = 245 · Entries = 568 · In = 28,849 · Out = 253 · Value = ₹78,71,209.89
> Table 'Item-wise: aaya, gaya, bacha (100)' ki pehli line: Item OPC si52611, Unit bag, Opening 0, In 19, Out 0
> Kisi tile / row par tap = agla level, wahi filters saath (`open`).

**Item-wise: aaya, gaya, bacha (100)** (ST7301, pehli 5 of 100 rows)

| Item | Unit | Opening | In | Out | Closing (bacha) |
|---|---|---|---|---|---|
| OPC si52611 | bag | 0 | 19 | 0 | 19 |
| OPC si52632 | bag | 0 | 20 | 0 | 20 |
| OPC si53301 | bag | 0 | 20 | 0 | 20 |
| OPC si53439 | bag | 0 | 20 | 0 | 20 |
| OPC si79165 | bag | 0 | 20 | 0 | 20 |

### Filter parity (website ↔ app)
| Website filter | App key | Kind | List | Choices | Default | Zaroori | Matlab |
|---|---|---|---|---|---|---|---|
| Items | `items` | multi | items | — | — | — | Khaali = sab items. |
| Sites | `sites` | multi | sites | — | — | — | Koi site na chuno = aapki sab sites (website jaisa). |
| From | `date_from` | date | — | — | — | — | Khaali = shuru se. |
| To | `date_to` | date | — | — | — | — | Khaali = aaj. |
| Type | `type` | choice | — | GRN, Bill Receive, Consumed, Issued, Transfer In, Transfer Out, Adj(+), Adj(-) (+1) | — | — | Khaali = sab. |

Drill-only (app khud bhejta hai): `table`, `offset`, `limit`

### Levels
Company (tiles) → Item → Ledger line

Report check: **OK**

## 7. Rules
- Kaun dekh sakta hai: Owner / Super Admin, ya right `operations.inventory.view`. Right nahi = Home par line `available: false` (app line nahi dikhata).
- Mana: `403 This report is not in your access.` (website ki apni line saath). Site-limited user ko company-wide report nahi.
- Sirf padhna: koi save nahi, Checking me kuch nahi jaata, Global History me entry nahi.
- Emergency Lock: company band ho to har call `451` (body `{"detail": ""}`, koi shabd nahi) → app turant sirf Darshan dikhaye, koi data nahi; Open ke baad purana session `401 Please sign in again.`; Unlink: `401 Unlinked` — app pehli tasveer par.
- Kuch na ho to 'Is filter me koi stock entry nahi.' Report check: entries = website; har item opening + in − out = closing.

### Pipeline
- `GET /api/owner-app/v1/reports/stock-ledger`
- `GET /api/owner-app/v1/check/stock-ledger`

## 8. Checklist
- [ ] Home / Aur reports par 'Stock Ledger' sahi jagah (#27) aur sahi naam se.
- [ ] Default filters se khulta hai; period line 'report ka apna period' dikhti hai.
- [ ] Filter 'Items' (`items`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Sites' (`sites`) website jaisa: same choices, same default, same result.
- [ ] Filter 'From' (`date_from`) website jaisa: same choices, same default, same result.
- [ ] Filter 'To' (`date_to`) website jaisa: same choices, same default, same result.
- [ ] Filter 'Type' (`type`) website jaisa: same choices, same default, same result.
- [ ] Level 'Company (tiles)' tap se khulta hai.
- [ ] Level 'Item' tap se khulta hai.
- [ ] Level 'Ledger line' tap se khulta hai.
- [ ] Report check: OK.
- [ ] Bina right wala user: line nahi dikhti; seedha call = 403.
- [ ] Emergency Lock par har call 451 → sirf Darshan, koi figure nahi; Unlink par 401.
- [ ] PDF / Excel website jaisi file deta hai.
