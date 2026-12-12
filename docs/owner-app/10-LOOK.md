# 10 — App ka roop: Light aur Dark (4.2)

Owner ka faisla (12 Dec 2026). Rang, akshar, naap ki poori table: `look/design-4.2.json`. 10 namoone ki tasveerein: `look/*.jpg`.
Tasveeron me test company (ST7301) ke asli label aur number hain, pipeline ke jawab se bane; koi AI se bani tasveer nahi.

## 1. Do roop

- **Light:** halka aasmani / lilac / pudina dhundh wala background; upar safed-sa dhundhla kaanch (frosted glass) ke cards.
- **Dark:** gehra navy-kaala, bahut halka daana (grain); upar dhuen jaisa kaanch.
- Dono me ek-do cheez ulti: light me sabse upar ka headline card gehra; dark me ek halka kaanch wala card. Baaki sab ek jaisa.
- Pehli baar app phone ka roop (system Light / Dark) leta hai. Settings me **Light / Dark switch**, Unlink button ke bagal me. Chuna hua roop phone par rehta hai
  (`05-APP-RULES.md` §7) — sirf yahi aur Draft naye phone par rehne wali cheezein hain.

## 2. Rang = website ka `tone`

Tile, chip aur number ka rang website ke `tone` se (navy, teal, blue, green, purple, rose, gold, slate). Kaanch ke andar wahi rang, dono roop me padhne layak
(dark me thoda chamakta). Tasveer `02-report-*`. App apna koi rang ya label nahi jodta.

## 3. Akshar

- Ek hi bundled font parivaar: **Noto Sans + Noto Sans Devanagari** (English, Hindi aur ₹ teeno; muft, OFL).
- Saare number **barabar chaudai** wale ank (`tnum`), Indian dhang (₹12,34,567.00). Rakam aur ginti kabhi 0 se gin kar upar nahi chadhti — seedha asli number.

## 4. Kaanch (blur) aur phone

- Android **9 aur upar** chale. Asli blur sirf Android **12+** par, aur sirf teen jagah: upar ki bar, neeche ki bar, neeche se khulne wala panel.
- Android 9–11 par wahi jagah halka rang (tint) — blur nahi.
- List ke cards par kabhi chalta hua blur nahi: pehle se bana see-through rang + ek patli roshni wali kinaar. (Sasta phone bhi 60 fps.)

## 5. Hilna (motion)

- Har hilna **150–250 ms**, halka. Button dabane par thoda chhota (0.97).
- Phone me "kam hilna" (reduce motion) chalu ho to koi animation nahi.
- Purana data dikhte hue naya aa raha ho to upar ek patli chalti line ("updating"); cards apni jagah se nahi hilte.
- Darshan alag hai: wahi photo poore parde par, **koi button, koi theme, koi kaanch nahi** (`05-APP-RULES.md` §2, badla nahi).

## 6. Tez (performance) — App Agent ki zimmedari

| Cheez | Had |
|---|---|
| PIN ke baad Home | ~1 second (pehle Home ka dhaancha, phir `/catalog` aur ginti) |
| Lambi list / table | 100 line ka panna (`page`) + sirf dikhti line banao (virtualization) |
| APK | 40 MB se chhota, Darshan ki 20 photos milakar |
| Photo bhejna | Pehle chhoti (1600 px, JPEG ~80), har photo ki progress |

## 7. Jab kuch galat ho

| Jawab | App kya dikhaye |
|---|---|
| `401` | Kuch nahi — seedha Darshan |
| `451` | Kuch nahi — seedha Darshan, memory aur saare draft saaf |
| `403` | Pipeline ki `detail` line; koi button nahi (`Unlinked` = `device_key` + draft mitao, Darshan) |
| `409` | Pipeline ki `detail` line; form / draft waisa hi |
| `423` | Chhoti "Save ho raha hai..." line, 2 second baad apne-aap wahi save key se (3 baar), phir "Try again" |
| `429` | Kuch nahi; `Retry-After` tak ruko |
| `503` / `5xx` | Pipeline ki line + "Try again"; kabhi khaali parda ya crash nahi |

## 8. Das tasveerein (`look/`)

| Tasveer | Light | Dark | Kya dikhata hai |
|---|---|---|---|
| Home | `01-home-light.jpg` | `01-home-dark.jpg` | Headline (Checking ki ginti + Create), 4 group ke folder, neeche ki bar |
| Report | `02-report-light.jpg` | `02-report-dark.jpg` | Lage hue filters (tick ke saath), tiles (tone rang), table, Excel / PDF / Report check |
| Create | `03-create-light.jpg` | `03-create-dark.jpg` | Kadam (Bharo → Jaanch → Save → Photo), Trip form, Jaanch ka nateeja, Draft row |
| Checking | `04-checking-light.jpg` | `04-checking-dark.jpg` | Waiting list (type chips) + neeche se khuli entry, 30 second ghadi, Check / Flag / Reject |
| Settings | `05-settings-light.jpg` | `05-settings-dark.jpg` | Aadmi, Light / Dark switch Unlink ke bagal me, Draft ginti, guide version |

Tasveerein website wale project me `backend/tools/owner_app_mockups.py` se banti hain (test company ke sign-in se, phone size 390 × 844). Yeh namoone hain:
app ka asli parda pipeline ke jawab (`kind`, `tone`, labels) se banta hai, tasveer ke shabd se nahi.
