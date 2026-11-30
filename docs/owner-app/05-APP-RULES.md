# 05 — App "धर्म" ke niyam

Yeh panna App Agent ke liye hai. Website wala project in niyamon ke hisaab se pipeline aur sign-in deta hai; app in niyamon ke hisaab se banta hai.

## 1. Pakke niyam

1. **Koi hisaab nahi.** App koi jod, ghatav, percentage, rounding ka faisla ya "total" khud nahi nikalta. Pipeline ka `value` + `kind` hi sab kuch hai (`01-PIPELINE.md`).
2. **Phone par kuch bacha kar nahi rakhna.** Koi report, list, number ya file phone par save nahi hoti (na database, na cache, na file). Bina internet ke sirf Darshan chalta hai.
3. **Labels English** (website jaise, pipeline jo deta hai wahi). App apne shabd nahi gadhta.
4. **Number Indian dhang me:** `₹1,63,415.00`.
5. **Ek darwaza:** sirf `/api/owner-app/v1/...`.
6. **Website jaisa:** har report me wahi filters jo pipeline batata hai; na kam, na zyada.
7. **Halka:** har screen sirf wahi maangti hai jo use dikhana hai. Lambi list 50-50, lambi table 100-100.
8. **Report na khule:** pipeline ki `detail` line + "Try again". Khaali ya andaze ka number kabhi nahi.
9. **App se koi entry nahi:** na Pass / Flag, na approve, na badlaav. Sirf padhna.

## 2. Pehla parda: Darshan

- App ka naam: **धर्म**. Icon dharmik (jaise ॐ ya diya). Company ka naam ya logo bahar kahin nahi.
- App khulte hi poori screen par sirf **श्री राम दरबार**. Na logo, na button, na "login", na company ka naam.
- Daayein-baayein swipe se 20 photos, isi kram me:
  1. श्री राम दरबार (hamesha pehla) 2. हनुमान जी 3. शिव जी 4. शिव–पार्वती 5. शिव परिवार 6. माँ दुर्गा 7. श्री कृष्ण 8. राधा–कृष्ण 9. माँ काली 10. ब्रह्मा जी
  11. विष्णु जी 12. ब्रह्मा–विष्णु–महेश 13. गणेश जी 14. माँ लक्ष्मी 15. माँ सरस्वती 16. लक्ष्मी–नारायण 17. सीता–राम 18. बाल गोपाल 19. कार्तिकेय जी 20. सूर्य देव
- Photos app ke andar hi rehti hain (bina internet ke bhi dikhti hain), ek hi sundar dhang ki. Owner koi bhi photo apni photo se badalwa sakta hai.
- Phone ke "recent apps" me bhi sirf Darshan ki photo dikhti hai, report nahi. Screenshot liya ja sakta hai.

## 3. PIN

- Photo par **2 second** dabaye rakhne se phone ka number keypad khulta hai. Koi box nahi, koi dot nahi, kuch type hota hua nahi dikhta.
- Sahi 4-digit PIN ka chautha ank padte hi Home khulta hai. Company code nahi maanga jaata.
- Galat PIN par kuch nahi hota — na sandesh, na kampan. Bas Darshan chalta rehta hai.
- App band karke dobara kholne par, ya 2 minute se zyada peeche (background) rehne par: phir Darshan, phir PIN.
- Lagataar 5 galat PIN: 15 minute tak PIN chupchaap nahi liya jaata; har baar yeh samay dugna. Ek din me 20 galat: phone apne-aap Unlink.
- PIN wahi hai jo us approve kiye user ka website par hai. Website par PIN badle to app me bhi turant wahi.

## 4. Phone jodna, Unlink (Phase 3 me banega — pate Phase 3 ke baad yahan likhe jayenge)

- Website: Settings → "Android app" → Owner ek maujooda user ka phone number chunta hai → Approve → ek baar ka **8-digit Link code** (10 minute, ek hi baar).
- App: Darshan par keypad khol kar 8-digit Link code (kuch dikhta nahi). App jud jaata hai; parde par kuch nahi badalta. Uske baad har baar sirf PIN.
- Ek approve = ek phone. Ek company me zyada se zyada 5 jude phone.
- Unlink (app ki Settings se ya website se): app turant Darshan par, phone par rakha sab kuch mita do, PIN se kuch nahi khulta. Dobara chalane ke liye website par naya Approve.
- User website par band ho jaye to uska app usi pal band.
- SMS / OTP nahi hai.

## 5. Emergency Lock ke waqt (Phase 3 me banega)

- Company lock ho to app me **sirf Darshan**; PIN se kuch nahi khulta; phone par rakha sab kuch mita do. Juda phone juda rehta hai.
- App ke andar lock kholne ka koi raasta nahi. Lock / Open sirf website ke sign-in parde se hota hai.
- App lock ke baare me kuch nahi dikhata (na sandesh, na nishaan).

## 6. Home aur report screens

- Home: company ka naam, aaj ki tareekh (`/version` ka `server_day`), Current Status ke card, neeche report groups ki saaf list (`/catalog` ke `groups`). Upar site chunne ki jagah.
- Report: upar ek line me lage hue filters (`applied.filters`) aur tareekh (`applied.period.text`); number par tap se neeche ka level (`open`).
- Filters neeche se khulne wale panel me; har global list me search aur "Show more".
- Website jaisa rang-dhang aur wahi English labels, taaki dono ek hi cheez lagen. Tile ka `tone` (navy, teal, blue, green, purple, rose, gold, slate) rang ka ishaara hai.
- Report ke neeche ek chhota "Report check" button: `/check/{id}` ka nateeja.
