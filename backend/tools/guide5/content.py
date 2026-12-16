"""Guide 5.0 words that are not in the code: the front pages, the phase missions, the masters' own pages, the Master Map and the scorecard.
Short Hinglish lines, the website's exact words. Every figure in the book comes from the test company ST7301 at build time, never from here."""

VERSION, BOOK = "5.2.0", "5.2"   # BOOK names the files: DHARM-GUIDE-<BOOK>.pdf, GUIDE-<BOOK>.md
TITLE = "धर्म — App Guide Book"

START = {
    "mission": ("\"धर्म\" ek company app hai: construction company ka Owner aur uske chune hue log phone par wahi dekhein aur wahi karein jo SitePe "
                "website par karte hain — har report, har book, har master, aur phase-dar-phase har entry. Phone kabhi paisa khud nahi ginta: har "
                "number aur har save website ka apna hai."),
    "how": ["Har page ke 8 hisse hain, hamesha isi kram me: 1 Kahan hai · 2 Mission · 3 Intention · 4 Screenshots · 5 Definitions · "
            "6 Example (rupee ke saath) · 7 Rules · 8 Checklist. Hissa 4 me teen tasveer: website laptop, website phone, aur App look (app me aisa dikhe).",
            "Phase ka page padho → wahi banao → us page ki Checklist se testing team pass / fail karti hai.",
            "Jo is book me nahi hai, woh app me nahi banta. Book aur website alag dikhein to website sahi hai; book theek hoti hai.",
            "Screenshots aur example sirf test company ST7301 / WA2606 ke hain. Koi PIN, code, phone number ya asli data is book me nahi hai."],
    "gate": ["Agla phase tabhi shuru hota hai jab Owner pichhla phase 'Accept' kare.",
             "Testing team har phase ki Checklist chalati hai; ek bhi line Fail = phase wapas App Agent ke paas.",
             "Website freeze hai: sirf testing team ki batayi galti theek hoti hai (bug fix)."],
}

AGENT = [
    "App Agent ek alag Emergent mobile app project hai. Use sirf yeh book aur Live address milta hai — kabhi PIN, code ya asli login nahi.",
    "Har call `/api/owner-app/v1` par jaati hai. Pipeline sirf badhta hai: koi purana jawab nahi badalta (backward compatible).",
    "Har screen ka data, figure aur refusal ki line server se aati hai. App apni taraf se koi jod / ghata / percentage nahi lagata.",
    "Har page ke hisse 4 me 'App look' tasveer = app me woh page aisa dikhe (design 4.2: rang, kaanch, akshar `10-LOOK.md`). Website ke screenshot sirf "
    "batate hain ki website par kya hai; app ka roop App look se. App look test company ke asli pipeline jawab se bana namoona hai.",
]

SHABDKOSH = [
    ("Party / Individual", "Koi bhi bahar wala jiske saath paisa ya maal ka len-den hai. Uska 'type' (Individual type) batata hai woh kaun hai."),
    ("Individual type", "Supplier, Contractor, Labour, Lender, Staff, Govt, Trip, Kiraya, Fee jaise types. Har type ka apna 'model' (kaise hisaab banta hai)."),
    ("Supplier", "Maal dene wala. Uska maal sirf Challan se aata hai; Bill challans se banta hai."),
    ("Site", "Kaam ki jagah. Har entry kisi site ki hoti hai (ya Office). Site-limited user sirf apni sites dekhta hai."),
    ("Project", "Kai sites ka samooh (work order ke saath)."),
    ("Master", "Woh list jisme se form chunte hain: Unit, Item Category, Item, Party, Site, Bank, Vehicle, waghaira."),
    ("Unit", "Naap: Bag, Kg, Ton, Nos, Cum. Item Category ke saath judti hai."),
    ("Item Category / Service", "Item ka samooh (Cement, Steel). Service = kaam / bhaada ki category (kind = service)."),
    ("Checking", "Har nayi ya badli entry Unchecked aati hai. Doosra aadmi (maker-checker) khol kar 30 second dekh kar Check / Flag / Reject karta hai."),
    ("Flag", "Checker ka sawaal: entry rukti nahi, par maker ko jawab dena hota hai."),
    ("Reject", "Entry galat: kisi jod me nahi ginti; theek karke dobara bhejni hoti hai."),
    ("Jaanch", "Save se pehle 'trial': website ka apna save chal kar wapas hota hai, aur figure dikhte hain. Kuch save nahi hota."),
    ("Milaan / Report check", "Pipeline ka number = website ka number. Har report ka 'Report check' dono ko milata hai."),
    ("Darshan", "App kholte hi PIN se pehle ka parda (Darshan screen)."),
    ("Draft", "Bhara hua form phone ke Keystore me (20 tak, 7 din). Kholne par Jaanch dobara."),
    ("Save key", "Har bhare form ka ek naya key. Wahi key dobara bheja = wahi ek entry (dohri entry kabhi nahi)."),
    ("Stamp", "Master ki padhi hui halat ka chhota code. Badalte waqt purana stamp = 'Kisi ne badal diya — dobara kholiye'."),
    ("App se", "Global History me phone se hui har save par yeh nishaan, phone ke naam ke saath."),
    ("In use", "Master kisi entry / master me laga hai: delete website ki line ke saath mana hota hai."),
    ("Band / Chalu (status)", "Master ko band karna (inactive): purani entries waisi hi, naye form me nahi dikhta."),
    ("Lock / Open (Emergency Lock)", "Owner ek tap me saare phone band karta hai: har call ka jawab `451` (khaali), app sirf Darshan dikhata hai. Open ke baad dobara PIN (purana session `401`)."),
    ("Unlink", "Ek phone ko company se hatana. Uska session turant khatm."),
    ("Link code", "Owner website par code banata hai; phone usse judta hai (PIN ke saath)."),
    ("PIN", "4 ank. Session 8 ghante; phir PIN dobara."),
    ("Period / Date range", "From–To din. Khaali = report ka apna period (aksar is financial year ki 1 April se aaj)."),
    ("FY", "Financial year: 1 April se 31 March."),
    ("Due / Advance", "Due = hum dete hain (ya lena hai); Advance = pehle diya paisa jo abhi kaam / maal se nahi kata."),
    ("TDS / GST", "Sarkari tax: TDS katta hai, GST bill par judta hai. App kabhi khud nahi ginti."),
    ("Drill / Level", "Report ka agla star: Company → Site → Party → Entry. Tile ya row par tap."),
    ("Report check OK", "Is report ka pipeline number website ke number se milta hai (build ke din test company par)."),
]

RIGHTS = [
    "Har button ka ek website right hai (jaise `masters.unit.create`). Right nahi = app button hi nahi dikhata.",
    "Phir bhi server khud mana karta hai: app kabhi right ka andaza nahi lagata; catalog ka `can` / `available` hi sach hai.",
    "Owner / Super Admin ke paas sab. Site-limited user ko company-wide reports nahi dikhte (website ka hi niyam).",
    "Refusal ki line website ki apni hai (jaise 'Permission denied: masters.unit.create'); app use waisa hi dikhata hai.",
]

FILTER_KINDS = [
    ("date", "Din (YYYY-MM-DD).", "Khaali = report ka apna din. From aur To dono, ya dono khaali.", "date_from=2026-04-01, date_to=2026-12-12"),
    ("multi", "Kai chune hue (comma se).", "Khaali = saare. Global list (sites, parties, items…) se bharo.", "sites=S1,S2"),
    ("one", "Ek chuna hua.", "Kuch reports bina iske nahi khulti (Zaroori).", "party=<party id>"),
    ("choice", "Report ki apni choices (jawab me `choices`).", "Default report batata hai.", "show=due"),
    ("text", "Khoj (search).", "Website ke search box jaisa: naam / number / remark me dhoondta hai.", "q=cement"),
    ("number", "Ank (rakam, din).", "Khaali = koi seema nahi.", "amount_min=10000"),
    ("flag", "Haan / Na (1 / 0).", "Khaali = website ka default.", "all_time=1"),
]
COMMON_FILTERS = [
    ("Date range + presets", "date_from / date_to", "Aaj, Is mahina, Is FY, All Time — app sirf din bhejta hai; preset ka matlab yahi do din hain."),
    ("Site", "sites / site", "Global list `sites`. Site-limited user ko sirf uski sites."),
    ("Project", "project_id", "Masters me sites ko project se chhota karta hai."),
    ("Party / Individual", "parties / party", "Global list `parties`; `type` se chhota hota hai."),
    ("Individual type", "party_types / type", "Global list `party-types`."),
    ("Item / Category", "items / category_ids", "Global lists `items`, `item-categories`."),
    ("Bank", "bank / banks", "Global list `bank-accounts` (Bank Book ki apni list `bank-book-banks`)."),
    ("Wallet", "wallet", "Global list `cash-wallets` (Phase 4)."),
    ("Staff", "user / staff", "Global list `users` (Employee tracking), Salary staff (Phase 8)."),
    ("Status / Checking status", "status / checked", "Report ki apni choices (Unchecked, Checked, Flagged, Rejected…)."),
    ("Entry type / module", "module / bill_types / modes", "Checking aur Registers ki apni choices."),
    ("Search", "q / keyword / search", "Website ka search box."),
    ("Sort", "sort / order / newest", "Website ka sort; app wahi bhejta hai."),
    ("Page", "offset / limit (100)", "Bade table 100-100 karke; footer hamesha poore table ka."),
]
COMBINE = ["Saare filters AND se judte hain (site AND party AND date).", "Ek filter ke andar kai values OR hain (S1 ya S2).",
           "Tile / row par tap = agla level, wahi filters saath (`open` link)."]

STAYS = ["13 Create forms (pehle Jaanch, phir Save, save key) aur unke photo (10 tak).", "Checking: list → kholna → 30 sec → Check / Flag / Reject.",
         "PIN, 8 ghante ka session, Link code, Lock / Open, Unlink.", "Light / Dark roop (frosted glass), tez Home.",
         "Pipeline `owner-app/v1`: sirf badhta hai, koi jawab nahi badalta.", "Draft: 20 tak, 7 din; save key 30 din."]

PHASES = [
    {"n": 0, "name": "Gold — har report aur har book", "color": "#B8860B",
     "mission": "Owner phone par poori company ka sach dekhe: Home ki 35 lines, har book aur har report, website ke poore filters ke saath.",
     "intention": "Subah ek nazar me fayda / ghata, dues, bank, cash, stock; kisi bhi number par tap karke entry tak pahunchna.",
     "results": ["35 Home lines + 'Aur reports' khulti hain, rights ke hisaab se.", "Har filter website jaisa (parity table 100%).",
                 "Har report ka 'Report check' OK; har drill level khulta hai.", "PDF / Excel jahan website deti hai."]},
    {"n": 1, "name": "Masters — dekhna, khojna, jodna, badalna, delete", "color": "#0F766E",
     "mission": "Form bharne se pehle ki saari lists (Unit → Item Category → Item → Party, Sites, Bank…) phone se bhi sambhali ja sakein.",
     "intention": "Site par khade-khade naya item / party jodna, galti theek karna, aur dekhna ki kaunsa master kahan laga hai.",
     "results": ["Har master: list + search + add + change + band/chalu + delete (sirf jahan website deti hai).",
                 "Website ki line ke saath refusal (In use, right nahi).", "Kisi ne beech me badla to 'Kisi ne badal diya — dobara kholiye'.",
                 "History me 'App se'. Lock / Unlink par turant band."]},
    {"n": 2, "name": "Challan aur Bill (har Individual sub-type) + stock", "color": "#1D4ED8",
     "mission": "Supplier ka maal (Challan → Bill) aur Trip / Kiraya / Fee ke bill phone se poore sambhalein, stock ke saath.",
     "intention": "Site par maal aate hi challan, photo, aur baad me bill; galti ho to edit / cancel website ke niyam se.",
     "results": ["Challan, Bill (challan se / direct jahan on), instalment, retention, TDS, GST.", "Trip, Kiraya, Fee registers, vehicle fuel.",
                 "Stock: GRN, consumption, return, transfer, adjustment, stock count.", "Site Transfers, Market Rates."]},
    {"n": 3, "name": "Payment (sirf account se)", "color": "#7C3AED",
     "mission": "Bank / UPI / cheque se har party payment, advance, refund aur TDS phone se — Bank Master ke account se.",
     "intention": "Bill ke saamne payment, advance aur wapas aaya paisa sahi jagah jaye; website jaisa hisaab.",
     "results": ["Payments (bill ke saamne, advance, refund, TDS).", "Other Income, Loans (drawdown, repayment, rate), Opening Balances."]},
    {"n": 4, "name": "Wallet (cash)", "color": "#C2410C",
     "mission": "Site ka cash (Roznamcha wallet) aur Daily Kharch phone se.", "intention": "Har rupaye ka hisaab, limit aur review ke saath.",
     "results": ["Wallets: setup, limit, access, transfer, ledger.", "Daily Kharch + expense review + other expenses.", "Wallet se cash payment."]},
    {"n": 5, "name": "P2", "color": "#BE185D", "mission": "P2 deals aur unki receipts / collections phone se.",
     "intention": "Deal se collection tak har kadam, cancel aur sudhar ke saath.", "results": ["P2 dashboard, deal, receipts, collections, cancel, correct-and-send-again."]},
    {"n": 6, "name": "Government", "color": "#15803D", "mission": "Govt Demand, RA receipts, Tax Office, PC, FD / BG phone se.",
     "intention": "Sarkari paisa aur zamanat ka poora hisaab, website ki chetavniyon ke saath.",
     "results": ["Govt Demand, Govt Receipts (SD tick, GST prefill).", "Tax Office, PC + officers.", "FD, BG: minimum % chetavni, close / release."]},
    {"n": 7, "name": "Contract (Labour contractor = Subcontractor)", "color": "#0E7490", "mission": "Labour Register, contracts aur Work Programme phone se.",
     "intention": "Thekedar ka kaam, uske bill aur site ka work programme ek jagah.",
     "results": ["Labour Register, contracts + monthly dues, subcontract bills.", "Work Programme: overview, matrix, stages, BOQ, material, approvals, templates."]},
    {"n": 8, "name": "Salary", "color": "#9333EA", "mission": "Staff, payroll, slips, haazri, bank file aur WhatsApp slips phone se.",
     "intention": "Mahine ki salary bina galti ke, Checking aur history ke saath.",
     "results": ["Staff, Designations, Payroll Run, slips (edit, cancel, Make again, PDF).", "Auto slips + Missing banner, Haazri, Bank file, Slips bhejiye.",
                 "Salary payments, Staff ledger, Salary reports, Staff advances, Salary TDS deposit."]},
]

WEBSITE_ONLY = ["Users aur Rights (/settings/users, /admin/access-control)", "Company reset, Backups, Storage, Seed center, CI pipeline",
                "Android app settings, Security, Client portal settings", "CEO area, Budget (/budget), Drive (/drive), CA portal links"]
SIGNUP = ("Company sign-up aur staff sign-up app me website jaise hi (/signup/company, /signup/employee): company ka naam, owner ka naam, phone, "
          "4 chune hue ank, PIN — company code turant. Koi CEO approval, in-app payment ya SMS nahi. Yeh Play Store pack ke saath aakhri build phase me.")

MASTER_PAGES = {
    "unit": ("Naap ke bina maal ka hisaab nahi: Bag, Ton, Nos, Cum.", "Sahi unit chun kar qty aur rate galat na ho.",
             "Unit ek naam + symbol + type hai; Item Category me judti hai. Kisi entry / item me lagi unit delete nahi hoti.",
             ["Item Category", "Challan", "Bill", "Stock", "Site Works"], []),
    "item-category": ("Items ko samooh me rakhna: Cement, Steel, Sand.", "Supplier ko sirf uski categories ka maal dikhe.",
                      "Category ki units chuni jaati hain; party (supplier) ki categories isi se. Item / party me lagi category delete nahi.",
                      ["Items", "Parties (supplier categories)", "Universal Report"], ["Units"]),
    "service": ("Kaam aur bhaade ki categories (Trip, Kiraya, Fee).", "Service bill sahi category me jaye.",
                "Item Category hi hai, `kind = service`. Isme service items (rate list) bante hain.", ["Trip / Kiraya / Fee", "Bills"], ["Units"]),
    "item": ("Har kharida jaane wala maal ek item.", "Challan / bill me item chunte hi unit aur rate sahi aaye.",
             "Item ek category me hota hai, unit aur HSN ke saath. Band item naye form me nahi dikhta.", ["Challan", "Bill", "Stock", "Market Rates"],
             ["Item Category", "Unit", "HSN"]),
    "party": ("Har len-den wala: supplier, thekedar, lender, staff, govt.", "Sahi party, sahi type, sahi bank — payment galat jagah na jaye.",
              "Party ka type uska model tay karta hai; PAN / GST, bank accounts, sites aur categories judte hain.",
              ["Challan", "Bill", "Payment", "Ledger", "Dues & Advance"], ["Item Category (supplier)", "Sites", "Bank accounts"]),
    "kharch-category": ("Daily Kharch ke khaane (chai-nashta, kiraya, diesel).", "Cash kharch sahi khaane me.",
                        "Wallet / Daily Kharch me dikhne ka switch; lagi category delete nahi.", ["Daily Kharch", "Wallet", "Category Kharch Report"], []),
    "vehicle": ("Gaadi ka number aur maalik.", "Trip / fuel sahi gaadi par.", "Vehicle number, type, maalik (apni / party ki).", ["Trip", "Vehicle fuel", "Challan"], ["Party (owner)"]),
    "labour-category": ("Mazdoor ki kism aur din ki dar.", "Labour register me sahi dar.", "Naam, code, daily / overtime rate.", ["Labour Register"], []),
    "equipment": ("Machine aur uska bhaada.", "Kiraya sahi machine aur site par.", "Naam, type, maalik, hourly / daily rate, abhi ki site.", ["Kiraya"], ["Party", "Site"]),
    "hsn-code": ("GST ke liye HSN code.", "Bill par sahi GST rate.", "Code, description, GST rate; item me lagta hai.", ["Items", "Bills"], []),
    "bg-purpose": ("Bank Guarantee kis kaam ki.", "BG ka maqsad saaf.", "Sirf naam; 'Others' hamesha rehta hai.", ["BG"], []),
    "site-work": ("Site ke kaam ki suchi (planned qty ke saath).", "Work Programme aur progress sahi kaam par.", "Site, kaam ka naam, planned qty, unit.",
                  ["Work Programme"], ["Site", "Unit"]),
    "client-company": ("billpe.com client portal ki client company (sirf Owner).", "Client ko sirf uski sites / individuals dikhein.",
                       "Client ka naam, portal naam, contact, sites, individuals.", ["billpe.com client portal"], ["Sites", "Parties"]),
    "project": ("Kai sites ka work order.", "Project-wise hisaab.", "Naam, code, client, work order no / value, din.", ["Sites", "Reports"], []),
    "site": ("Kaam ki jagah; har entry ki ghar.", "Sahi site par entry; site-limited user ki seema.", "Project, naam, code, pata, Office site.",
             ["Har entry", "Har report"], ["Project"]),
    "bank-account": ("Company ke apne bank account (Bank Master).", "Payment sahi account se; Bank Book sahi.",
                     "Bank, account naam / no, IFSC, branch, opening balance. Screen par account no ke sirf aakhri 4 ank.", ["Payments", "Bank Book", "Salary bank file"], []),
    "site-party": ("Kaunsi party kis site par kaam karti hai.", "Form me site chunte hi sahi parties.", "Site ↔ Party jod; jodna aur hatana.",
                   ["Challan", "Bill", "Labour"], ["Site", "Party"]),
}

MAP_EDGES = [
    ("Unit", "Item Category", "har category ki units"), ("Item Category", "Item", "item ek category me"), ("Item", "Party", "supplier ki categories ke items"),
    ("Site", "Party", "site par kaam karne wali parties"), ("Party", "Bank accounts", "party ke apne account"), ("Staff", "Party", "har staff ek party"),
    ("Bank Master", "Payments", "payment kis account se"), ("Kharch Category", "Daily Kharch", "kharch ka khaana"),
    ("Vehicles / Equipment / Services", "Trip / Kiraya", "bhaade ka aadhar"), ("Labour category", "Labour", "dar"), ("HSN", "Item / GST", "GST rate"),
    ("BG Purpose", "BG", "maqsad"), ("Site Work", "Work Programme", "kaam ki suchi"), ("Client Company", "billpe.com", "client portal"),
]
LATER_MASTERS = [("Market Rates", 2), ("Opening Balances", 3), ("Wallets", 4), ("P2 partners", 5), ("PC officers", 6), ("Contracts", 7),
                 ("Salary Staff, Designations", 8)]

SCORE = [
    ("Screen coverage", "Inventory ki har website screen ka phase likha hai", "inventory"),
    ("Report coverage", "Home ki 35 lines + 'Aur reports' ke saare report pipeline me", "reports"),
    ("Filter parity", "Har report ka har website filter app me same naam / default", "parity"),
    ("Number parity", "Report check OK (pipeline = website)", "checks"),
    ("Drill depth", "Har level (Company → Site → Party → Entry) khulta hai", "levels"),
    ("Masters coverage", "Phase 1 ke saare masters: list / add / change / band / delete", "masters"),
    ("Rights parity", "Button tabhi jab website right; server bhi mana kare", "rights"),
    ("Refusal words", "Mana karne ki line website ki apni", "refusals"),
    ("Company / site separation", "Koi company / site doosre ka data nahi dekhti", "isolation"),
    ("Retry safety", "Save key: dohri entry kabhi nahi", "retry"),
    ("Conflict safety", "Stamp: purani halat par badlaav mana", "conflict"),
    ("History 'App se'", "Har phone save Global History me 'App se'", "history"),
    ("Checking flow", "Nayi / badli entry Checking me; maker khud check nahi karta", "checking"),
    ("Emergency Lock / Unlink", "Ek tap me saare phone band", "lock"),
    ("Session & PIN", "8 ghante, PIN, Darshan parda", "session"),
    ("Speed", "Pehla khulna ≤ 2.5 s (slow 4G), report ≤ 1.5 s", "speed"),
    ("Privacy", "Book me koi PIN / code / asli data nahi; account ke aakhri 4 ank", "privacy"),
    ("Clarity", "Har page ke 8 hisse, screenshot, example, definitions", "clarity"),
    ("Testability", "Har page ki pass / fail checklist", "testability"),
    ("Store readiness", "Play Store pack: listing, privacy, data safety, account delete", "store"),
]
