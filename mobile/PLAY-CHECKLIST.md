# Play Store checklist — owner ke steps (धर्म, internal testing)

Sab kuch aapke Google account se hota hai. App abhi publish nahi hua hai; yeh list usi ke liye hai.
ContractPe baad me aayega, apne alag Emergent project se — yeh list sirf **धर्म** ke liye hai.

## 1. Google Play developer account
- [ ] https://play.google.com/console par jaiye, apne Google account se sign in kariye.
- [ ] "Developer account" banaiye (ek baar ki fees lagti hai, card se).
- [ ] Apni pehchaan (ID) aur phone verify kariye — Google kuch din le sakta hai.

## 2. App banaiye
- [ ] Play Console → **Create app**.
- [ ] App name: **धर्म** · Default language: English (India) · App · Free.
- [ ] Declarations tick kariye (policies, US export laws).
- [ ] Package name pehli upload se tay hota hai: **com.dharm.darshan** (yahi AAB me hai, badalna nahi).

## 3. AAB upload (Emergent se)
- [ ] Emergent me **Publish → Play Store build** dabaiye, build banne dijiye, **.aab** file download kariye.
- [ ] Play Console → Testing → **Internal testing** → Create new release → AAB upload kariye.
- [ ] "Play App Signing" ko haan kahiye (Google signing key sambhalta hai).
- [ ] Release name: 1.0.0 (1). Release notes: "Pehla internal test".

## 4. Listing bhariye (STORE.md se copy kariye)
- [ ] **Main store listing**: short description, full description (English; Hinglish chahein to Hindi translation me).
- [ ] App icon: `store/dharm/icon-512.png` · Feature graphic: `store/dharm/feature-graphic.png`.
- [ ] Phone screenshots: `store/dharm/` ki 01–08 (Light) aur 02, 04 (Dark) — demo company ki, asli data nahi.
- [ ] Category: **Business** · contact email daliye.
- [ ] **Privacy policy**: `PRIVACY.md` ka text apni website par daliye ([naam], [email], [date] bhar kar), us page ka link daliye.
- [ ] **App content**: Data safety (STORE.md ki table jaisa), Content rating questionnaire (STORE.md ke jawab),
      Target audience: 18+ / business, Ads: No, App access: test ke liye ek demo login (company code, phone, PIN) dijiye.
- [ ] Account deletion link: **https://sitepe.app/delete-account**.

## 5. Internal testing, testers, roll out
- [ ] Internal testing → **Testers** → email list banaiye, testers ke Gmail daliye (100 tak).
- [ ] Release **Review** → **Start rollout to Internal testing**.
- [ ] "Copy link" se opt-in link testers ko bhejiye; woh link kholkar "Become a tester" dabayein, phir Play Store se install.
- [ ] Testers se phone par check karwaiye: sign in, reports, Checking, masters, Account band karo ka rasta.

## Yaad rakhiye
- Har nayi build me versionCode badhta hai (Emergent build karta hai); purani AAB dobara upload nahi hoti.
- Public release se pehle: privacy policy ka link chalu ho, aur screenshots me koi asli naam ya phone na ho
  (`store/dharm/leak-check.json` dekhiye — sab "leaks: []").
