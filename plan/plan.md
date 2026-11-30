# Android app page: bada Yes/No confirm + Guide download

Settings > Android app par Unlink, Cancel aur Unlink all dabane par turant kuch nahi hoga. Pehle ek bada "pakka?" box khulega jisme bade **Yes** aur **No** buttons honge.
Isi page par Owner ke liye ek **Download guide (.zip)** button aayega. Is zip mein poori Android App Agent guide hogi, jise aap kisi bhi app builder ko de sakte hain.

## Kiske liye
- **Company Owner:** sirf Owner hi phone unlink kar sakta hai aur guide download kar sakta hai.
- **Android app banane wala (bahar ka builder / agent):** usse zip file ya GitHub folder diya jayega.

## Core features aur experience

### 1. Bada Yes/No confirm (abhi ka chhota browser popup hat jayega)
- **Unlink (linked phone):** "Unlink" button dabane par screen ke beech mein ek bada box khulega.
  - Heading: **Unlink this phone?**
  - Box mein person ka naam aur phone number dikhega.
  - Ek line batayegi kya hoga: "The app on this phone closes at once. To use it again, approve it again."
  - Neeche do bade buttons: **No** (saada) aur **Yes** (laal).
- **Cancel (jo phone abhi code ka intezaar kar raha hai):** wahi box khulega, heading **Cancel this Link code?** ke saath.
- **Unlink all:** wahi box khulega, heading mein ginti dikhegi, jaise **Unlink all 3 phones?**, aur line hogi "The app closes on every phone at once."
- **Yes dabane par:**
  - Yes par chhota spinner ghoomega aur dono buttons tab tak band rahenge.
  - Kaam ho jaane par box band hoga aur "Unlinked" jaisa chhota message aayega.
- **Galti ho jaye to:**
  - **No**, box ke bahar click, ya Esc dabane se box band ho jayega aur kuch nahi badlega.
  - Agar server mana kare, to error usi box ke andar dikhega aur phone linked hi rahega.
- Mobile par bhi dono buttons bade honge aur ungli se aasani se dab jayenge.

### 2. Guide mein naya rule
- Guide ke app rules mein ek line judegi: Android app ke andar bhi phone Unlink karne se pehle wahi bada Yes/No box aaye. Koi bhi aisa kaam jo wapas na ho sake, ek click mein na ho.
- Guide ka version badhega aur guide ke CHANGELOG mein yeh badlav likha jayega.

### 3. Download guide (.zip)
- Settings > Android app par ek **Download guide (.zip)** button hoga, sirf Owner ko dikhega.
- **Zip mein kya hoga:**
  - Poora `docs/owner-app/` folder: README, pipeline, saari reports, global lists, milaan, app rules, findings, changelog aur saari sample files.
- **Zip mein ek "START-HERE" note bhi hoga:**
  - Website ka address jisse app ko baat karni hai.
  - Guide version aur zip banne ki tareekh.
  - Address wahi hoga jahan se zip download hui. Live website se download karein to Live address aayega, Preview se karein to Preview address.
- Zip mein koi PIN, code, password ya token nahi hoga.

### 4. GitHub link
- Guide pehle se codebase mein `docs/owner-app/` folder mein hai.
- Chat box ke **Save to Github** button se code GitHub par jaane ke baad, us folder ka link builder ko diya ja sakta hai.

## User flow
1. Owner Settings > Android app kholta hai.
2. Kisi phone ke aage Unlink / Cancel dabata hai, ya upar Unlink all dabata hai. Bada Yes/No box khulta hai.
3. Owner **Yes** dabata hai to phone unlink ho jaata hai. **No** dabata hai to kuch nahi badalta.
4. Guide chahiye to **Download guide (.zip)** dabata hai. File phone ya computer mein save ho jaati hai.
5. Owner woh zip, ya GitHub folder ka link, apne Android app builder ko de deta hai.

## UI/UX feel
- Page ka abhi wala teal/white look hi rahega.
- Yes/No box saaf aur bada hoga: peeche halka andhera, beech mein safed box, bada heading, ek-do line ki baat.
- **Yes** laal rahega kyunki yeh khatre wala kaam hai. **No** saada rahega.
- Download button baaki buttons jaisa outline style mein, download icon ke saath.
- Labels English mein rahenge.

## Implementation phases
- **Phase 1 (MVP, abhi banega):**
  - Teen jagah bada Yes/No box: Unlink, Cancel aur Unlink all.
  - Guide mein naya rule aur version badhna.
  - Owner ke liye Download guide (.zip) button, START-HERE note ke saath.
- **Phase 2 (baad mein, abhi nahi):** Settings > Security mein Lock/Open codes save ya badalne se pehle bhi wahi bada Yes/No box.
- **Phase 3 (baad mein, abhi nahi):** Bahar ke builder ke liye guide ka ek chhota share link jo bina login khule aur 24 ghante mein khud band ho jaye.

## Assumptions (bina pooche liye gaye faisle)
- Waiting-for-code wale phone ka **Cancel** button bhi Unlink jaisa hi kaam karta hai, isliye uspe bhi wahi bada Yes/No box aayega.
- Buttons par seedha **Yes** aur **No** likha hoga, jaisa aapne kaha.
- Unlink ka asli kaam (server, rights, sirf-Owner wala rule, 5 phone ki limit) bilkul nahi badlega. Sirf confirm karne ka tareeka badlega.
- Guide download sirf signed-in Owner kar sakega. Bina login wala public link abhi nahi banega, kyunki guide mein app ke saare API raaste likhe hain (Phase 3 dekhein).
- Zip mein wahi guide hogi jo abhi codebase mein hai. Download karte waqt reports dobara jaanch kar nayi guide nahi banegi.
- Settings > Security page aur baaki koi screen is kaam mein nahi chhuegi.
- Kuch Live par nahi jayega. Sab Preview mein rahega, deploy aap final review ke baad karenge.
