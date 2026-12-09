# SitePe — 1 January launch ki taiyaari: bache sudhaar, Company Other Income aur har company ke liye save ke baad tezi

SitePe ek construction ERP hai. Isme site ka kharcha, aamdani, salary, jama, Checking aur CA ki Tally file ek jagah chalti hai.
Is round ka lakshya: jo figure galat ya purane dikh sakte hain wo band hon, company ki "Other Income" ki ek jagah bane, aur 1 January ko aane wali har company ko save ke baad turant sahi figure milein.

## Kiske liye
- **Owner, super admin aur accountant:** roz entry daalte hain aur Dashboard / Dues Book dekhte hain.
- **Checker:** har entry pakki karta hai.
- **CA:** poori company ki ya sirf share ki gayi sites ki Tally file aur Milaan dekhta hai.

## Mukhya kaam aur anubhav

### 1. Figure kabhi galat ya purane nahi
- **Dashboard:** jab koi doosra save chal raha ho, us beech pichhle figure nahi dikhenge. "Figure update ho rahe hain…" likha aayega, phir naye figure.
- **Salary TDS, sarkari niyam (Section 192: TDS asli payment par kat-ta hai):**
  - Jo Journal CA ko ja chuka hai, wo kabhi nahi badlega, na uski tareekh, na rakam.
  - Galat payment ulti hui, to ulti wale din ulta Journal banega.
  - Asli zinda payment ke din naya Journal banega. Agar wo din CA ko bheje ja chuke mahine mein padta hai, to naya Journal ulti wale din banega.
  - Pichhli tareekh par baad mein daali gayi payment kisi bheje hue Journal ko nahi hilayegi.
  - Cash payment kabhi bhi ho, bank payment se pehle ya baad, Milaan mein "Salary TDS: payment Audit me nahi" ki line sahi aayegi.
- **Royalty / cess wapsi:** wapsi ulti karne par bhi Tally mein wahi khaata lagega jo wapsi ke waqt chuna tha.
- **Kai sites wali salary:** har site ka hissa paisa-paisa payroll jaisa hoga. Site CA ke figure payroll se bilkul milenge.

### 2. Company Other Income (nayi jagah)
- Company ki random aamdani ke liye ek hi jagah. Misaal:
  - staff ne paisa lautaya
  - scrap bika
  - koi aur chhoti aamdani
- **Entry mein:** tareekh, rakam, kahan se aaya, bank ya cash, aur note.
- **Kaun daal sakta hai:** owner, super admin aur accountant.
- Har entry baaki entries ki tarah Checking mein jayegi. Galti ho to Checking se pehle edit hogi, uske baad pehle jaisa sudhaar.
- **Kahan gini jayegi:** sirf company ke munafe mein. Kisi site ka kharcha ya aamdani nahi badlegi. Dashboard aur Company Analysis mein alag line aayegi.
- **Staff ne salary lautayi:**
  - Wo Other Income mein usi din jayegi.
  - Salary ka kharcha usi office / site par rahega jahan diya gaya tha.
  - Kata hua TDS nahi badlega.
- **CA ki Tally file:** bank wali Other Income "Other Income" khaate mein jayegi. Cash wali baaki cash entries ki tarah Audit se bahar rahegi. Milaan mein iski line hogi.

### 3. Form aur screen ke sudhaar
- **Receipt ka GST %:** har site ka tareeka aur % usi site ki aakhri save hui receipt se aayega.
  - Bina save kiya chunaav agli receipt mein nahi aayega.
  - Site ka data der se aaye, to bhi aapka chuna % nahi mitega.
  - "GST andar" se "GST alag se joda" wali site par jaane par purana % nahi rahega.
- Time Extension ka switch band ho, tab bhi royalty wapsi ho sakegi.
- Wapsi ki tareekh ka "Badlein" button sirf payment edit ka haq rakhne walon ko dikhega.
- **Dashboard ka overdue card:** har jama ki alag baaki rakam dikhegi.
- **CA secret link:** share ki gayi sites ki overdue jama dikhengi, CA ki maujooda screen ke andar.

### 4. Save ke baad tezi, har company ke liye apne aap
- Saari companies ko apne aap milegi, 1 January ko aane wali nayi companies ko bhi.
- **Kai server ho tab bhi:** har server khud dekhega ki kisi company mein naya save hua hai. Jo screen wahan haal mein khuli thi, uske naye figure turant taiyaar karega. Ye ek bahut halka check hai, iske liye koi naya kharcha nahi.
- **Chalu karne ka tareeka:**
  - Pehle production mein "chupchaap milaan" chalega. Taiyaar figure ko naye hisaab se ek-ek paise tak milaya jayega.
  - Kam se kam 3 din aur 200 milaan bina ek paisa farak ke poore hon, tabhi tareeka apne aap sab par chalu hoga.
  - Kabhi bhi ek paisa farak aaya, to tareeka turant apne aap band ho jayega aur purana tareeka chalega.
- **Super admin ka switch:** bina server restart ke kisi bhi tareeke ko turant band ya chalu kar sakega.
- Jo do naye tareeke abhi production mein sab par chalu hain, wo bhi isi milaan se guzrenge.
- Site wale CA ki Tally file data badhne par bhi tez rahegi. Iske liye database mein do index judenge.

### 5. Upstash (saanjha memory store)
- **Pichhli galti ka sudhaar:** US East wale store ki chaabi 9 December se app mein maujood hai. Maine galat kaha tha ki nahi mili.
- 237 ms ki raftaar Preview server se naapi gayi thi. Asli app (production) ka server kahin aur ho sakta hai.
- Agle Publish ke baad production server khud store ki raftaar naap kar apne record (log) mein likhega. Main wahan se padh lunga.
- 30 ms ke andar aaya to store isi milaan wale tareeke se chalu hoga. Usme sirf figure jayenge, party ka naam ya phone nahi.
- 30 ms se upar aaya to store band rahega. App bina store ke bhi har server par tez rahegi, upar bataye halke check se.

## Kaam ka flow
1. Main sab Preview mein banata hoon, chhote alag-alag pocket mein. Har pocket ki 3–6 jaanch hongi.
2. Ek pocket ka kaam doosre ko nahi chhuega.
3. Sab pass hone par aap Publish karte hain.
4. Production mein chupchaap milaan chalta hai. 3 din saaf rahe to tezi apne aap sab companies par chalu hoti hai.
5. Store ki production raftaar ka record padh kar store ka faisla hota hai.

## UI/UX ka ehsaas
- Nayi screen sirf Other Income ki. Wo bhi Receipts ke paas, waise hi saadi jaise baaki entries.
- Baaki sab maujooda screen par chhote sudhaar hain, koi redesign nahi.
- Saaf Hinglish sandesh, jaise "Figure update ho rahe hain…", "Dobara dekhein", "Sirf jaankari".

## Kaam ke phase

### Phase 1 (abhi banega)
- Upar ke 1–5 saare kaam:
  - figure ke sudhaar
  - sarkari niyam wala Salary TDS
  - Company Other Income
  - form ke sudhaar
  - har server par save ke baad tezi, chupchaap milaan, apne aap chalu aur band, bina restart ka switch
  - do index
  - production mein store ki raftaar ka record
- Poori jaanch ke saath:
  - 9 companies ka ek-ek paise tak milaan
  - companies ka aapas mein alag rehna
  - pehle se bane kaam par koi asar nahi
  - save ke baad Dashboard aur Dues Book: badi test company 300 ms, baaki 150 ms, dobara kholna 50 ms, save 300 ms, galtiyan 0.1% se kam

### Phase 2 (har kharche par aapki haan ke baad)
- Production jaisa bhaari load: 20 companies aur unke poore staff ek saath.
- Zaroorat ho to bade ya apne aap badhne wale server.
- Dheeme 4G par pehli baar khulna 2.5 second mein.
- Saanjha store, agar production mein 30 ms ke andar aaye.
- "Sirf badla hua dobara ginna", chupchaap milaan ke saath, taaki peeche ka kaam aur halka ho.
- Raat ki jobs ki jaanch 2 January 2027 ke baad.

### Phase 3
- Database ka batwara.
- India mein hosting.
- 10 lakh staff ki taiyaari.

## Maan kar chal rahe hain (bina pooche liye gaye faisle)
- **Salary TDS:**
  - Sarkari niyam: TDS asli payment par kat-ta hai.
  - CA ko bheja hua kabhi nahi badalta. Sudhaar hamesha nayi tareekh par.
  - Business ki Salary / Bank kitaab nahi badalti, ye sirf CA ki Tally file ka niyam hai.
- **Salary lautana:** staff ka lautaya paisa Company Other Income hai. Salary ka kharcha kam nahi hoga. Ye aapka niyam hai.
- **"Ulta" button wahi rahega:** ye sirf galat entry sudharne ke liye hai, Checking ya CA ke baad. Asli lautaya paisa Other Income mein jata hai.
- **Other Income:**
  - Owner, super admin aur accountant dekh sakte hain, Checking wale checker bhi.
  - Site tak seemit staff aur CA site link isme nahi dekhenge, kyunki ye company-level hai.
- **Chupchaap milaan halka rahega:** har 10 mein se 1 khulne par, aur sirf jab server khaali ho.
- **Apne aap chalu hone ki shart:** 3 din, 200 milaan, 0 paisa farak. Ek bhi farak aaya to turant band.
- **Store:** production raftaar padhne ke liye koi nayi screen nahi. Server ka record (log) padha jayega.
- **Kaam ka tareeka:**
  - Kaam sirf Preview mein. Test entries sirf ST7301 aur WA2606 mein.
  - Koi data delete nahi hoga, raat ki jobs nahi chalayi jayengi.
  - Publish sirf aap karenge.
- Golden / diamond rules hamesha follow honge.
