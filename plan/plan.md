# धर्म phone app: सिर्फ 50 main reports, सही-पन पहले, फिर speed

Phone app पर सिर्फ वही 50 main reports दिखेंगी जो owner ने चुनी हैं। हर report website के उसी जवाब से बनेगी, उसका मिलान होगा, और वो जल्दी खुलेगी।
Check everything और phone का export background में चलेंगे। पहले data के सही-पन के बचे काम होंगे, फिर speed के।

## किसके लिए
- **Company owner और staff**, जो धर्म phone app से reports देखते और जाँचते हैं।
- **Website के users।** उनके लिए बस Approval Workflow में date चुनने का एक नया तरीका जुड़ेगा। बाकी website वैसी ही रहेगी।
- **Owner**, जिसकी हाँ से हर बड़ा switch production पर चालू होगा।

## मुख्य बातें और अनुभव
- **Phone पर सिर्फ 50 reports:** owner की चुनी सूची, चार हिस्सों में:
  - A: साझा engines (1–10)
  - B: Books (11–20)
  - C: Payments, Bills, Challans, P2, Wallet, Labour (21–40)
  - D: Company status और Insights (41–50)
  - बाकी reports phone से सिर्फ छिपेंगी, कुछ delete नहीं होगा। Website पर सब वैसी ही रहेंगी।
- **हर role को वही दिखेगा जो आज दिखता है:** इन 50 में से जो report उसे आज मिलती है, वही। Drill-down levels भी वैसे ही रहेंगे।
- **एक item, एक report:** जिस item में एक ही data के कई views हैं (जैसे Payments analysis: summary / party type / bank / history), वो phone पर एक report होगी। उसके अंदर "दिखाओ" से view चुना जाएगा। इसलिए गिनती 50 से ज़्यादा नहीं होगी।
- **Check everything background में:**
  - Phone पर शुरू करते ही progress दिखेगा, और पूरा होने पर "तैयार" संदेश।
  - इसमें सिर्फ यही 50 reports होंगी, row check के साथ: पहली line, हर तीसरी, आखिरी line, और हर total।
  - बीच में रुका तो वहीं से आगे चलेगा। नया नतीजा आने तक पुराना दिखता रहेगा।
- **Phone का export background में:**
  - CSV / Excel / PDF दबाते ही "तैयार हो रहा है", फिर download।
  - कुछ नहीं बदला तो वही file फिर मिलेगी।
  - Website का export बिल्कुल पहले जैसा रहेगा।
- **हल्के जवाब:** phone के बड़े जवाब (1–4.6 MB) दबाकर भेजे जाएँगे। Numbers वही रहेंगे, mobile data कम लगेगा।
- **Approval Workflow में दोनों तरीके** (website और phone दोनों पर):
  - "As on" date: उस दिन तक क्या pending है। Default यही रहेगा।
  - "From–To": उस अवधि में आई entries।
- **Guide:** हर phase में phone app के लिए जो बदलेगा, वो उसी phase में guide के नए version में लिखा जाएगा।

## User flow
1. Owner phone खोलता है और चार हिस्सों में 50 reports देखता है।
2. कोई report खोलता है। जवाब website के उसी जवाब जैसा होता है।
3. "Check everything" दबाता है → progress दिखता है → "तैयार" → जो line गलत हो, वो साफ़ दिखती है (जैसे "line 4 · Amount: phone 3,000 / website 5,000")।
4. Export दबाता है → "तैयार हो रहा है" → download।
5. Website user Approval Workflow में "As on" या "From–To" चुनता है।

## UI/UX का अनुभव
- Phone पर सूची छोटी और साफ़ होगी: सिर्फ 50, चार हिस्सों में।
- लंबे काम (Check everything, export) phone को रोकेंगे नहीं। Progress और "तैयार" का संदेश दिखेगा।
- Website की screens नहीं बदलेंगी। सिर्फ Approval Workflow का date चुनने वाला हिस्सा बदलेगा।

## Implementation phases

### Phase 1 — सही-पन + phone पर 50 + background Check और export (अभी बनेगा)
**सही-पन**
1. R-BUG-480: phone पर "To date" उस दिन की हर entry ले, चाहे entry में समय भी लिखा हो। पहले देखा जाएगा कि कौन-सी reports पर असर है, फिर सुधार।
2. 480 का सबूत: आखिरी दिन रात 11:59 वाली entry phone और website, दोनों पर दिखे।
3. R-BUG-477/483: पुरानी company के पहले save में masters उसी सुरक्षित save के अंदर बनें। दो लोग एक साथ पहला save करें तो कोई fail न हो, और किसी पुरानी Kharch category की visibility न बदले।
4. 477/483 का सबूत: अलग scratch जगह पर दो एक साथ saves।
5. Approval Workflow: "As on" (default) और "From–To" दोनों, website और phone पर।
6. Approval Workflow का मिलान: "As on" का जवाब पहले जैसा रहे; "From–To" में सिर्फ उस अवधि की entries आएँ।

**Phone पर सिर्फ 50**

7. 50 reports की पक्की सूची, और हर एक का phone की report से जोड़।
8. जो 50 में हैं पर phone पर अभी नहीं, उन्हें website के उसी जवाब से जोड़ना।
9. कई views वाले item phone पर एक report हों, अंदर "दिखाओ" के चुनाव के साथ।
10. बाकी reports phone से छिपाना। कुछ delete नहीं होगा, website पर कुछ नहीं बदलेगा।
11. Roles: हर role को इन 50 में से वही दिखे जो आज दिखता है।
12. Drill-down levels वैसे ही रहें।

**Check everything background में**

13. Phone पर शुरू करो → progress → नतीजा, सिर्फ इन 50 पर।
14. Row check (पहली, हर तीसरी, आखिरी line और total) इसी में।
15. बीच में रुके तो वहीं से आगे; नया आने तक पुराना नतीजा दिखे।
16. एक company का check दूसरों को धीमा न करे; एक company का एक समय पर एक ही check चले।
17. पूरा होने पर phone पर "तैयार" संदेश।
18. पुराना तुरंत वाला check पुराने app के लिए चलता रहे, अब सिर्फ 50 पर।

**Phone export background में**

19. Phone पर CSV / Excel / PDF: दबाओ → "तैयार हो रहा है" → download।
20. कुछ नहीं बदला तो वही file दोबारा मिले, फिर से न बने।
21. बड़ी file भी बिना रुके बने।

**हल्के जवाब और guide**

22. Phone के बड़े जवाब दबाकर भेजना; numbers वही।
23. Guide का नया version: 50 की सूची, Check और export का नया तरीका, Approval Workflow की दोनों dates, दबे हुए जवाब।
24. ST7301 और WA2606 पर पूरा मिलान, testing_agent की जाँच, फिर owner की हाँ।

### Phase 2 — इन 50 के पहले से तैयार जवाब: A और B (बाद में)
1. 50 reports को नापना (समय, size), एक बड़ी नकली company पर भी, अलग scratch जगह में।
2. "सिर्फ छुआ data" नियम: हर save सिर्फ अपने हिस्से (bills, payments, wallet, stock …) को नया बताए।
3. हर report अपने आप दर्ज करे कि वो कौन-से हिस्से पढ़ती है।
4. तैयार जवाब rights के हिसाब से अलग, ताकि किसी को किसी और का जवाब कभी न मिले।
5. 10 लोग एक साथ खोलें तो भी जवाब एक ही बार बने।
6. Save के बाद, पिछले 20 मिनट में खुली reports background में फिर तैयार हों।
7. अपने आप मिलान: खाली server पर 10 में से 1 बार ताज़ा जवाब बनाकर पैसे-पैसे तक मिलाना। फ़र्क मिलते ही वो report तुरंत बंद।
8. हर report का switch: SHADOW → CANARY → ENABLED (3 दिन + 200 मिलान + 0 फ़र्क)।
9. Speed के आँकड़े: कितनी बार तैयार जवाब मिला, कितनी बार नहीं, कितना समय लगा।
10. Guide: phone के लिए जवाब वही रहेगा, बस जल्दी आएगा।
11–20. A, साझा engines, हर report का एक pocket: Current Status · Company Insights · Total Party Dues · Dues & Advance Book · Money Summary · Sites Money Snapshot · Party-wise aggregate · Site parties · Site Trade Dues · Outstanding
21–30. B, Books, हर book का एक pocket (बंद महीने लंबे समय तक तैयार): Universal Report · Audit Book · CA Book + Tally · Bank Book · Cash Day Book · Wallet ledger · Party ledger · Staff ledger · TDS Register · Stock ledger

### Phase 3 — C और D के तैयार जवाब + scale का सबूत + rollout (बाद में)
1. Payments register + Payments analysis
2. Bills register + Bills analysis
3. Supplier due summary + Suppliers unchecked
4. Challans + Receipts registers
5. P2 की पाँचों reports
6. Wallet की तीनों reports
7. Labour की तीनों + Subcontract report
8. Cash flow + Where money went
9. Gross / Net profit + Site P&L / performance
10. Expense family
11. Approval Workflow + Checking pending
12. Document Aging + Exception report
13. Stock valuation + Real Stock Status
14. Owner Alerts + KPI
15. Load test: 100 users (preview)
16. Load test: 1,000 users
17. सबसे धीमी 10 reports का सुधार
18. 50 reports की queries पर indexes की फिर से जाँच
19. बड़ी company पर memory और CPU की जाँच
20. Monitoring और alerts
21. Rollback drill: switch बंद करते ही एक मिनट में पुराना रास्ता
22. Production पर हर report का switch सिर्फ owner की हाँ से
23. 1 लाख users के test का plan (अलग environment का खर्च, सिर्फ owner की हाँ से)
24. बंद महीनों के जवाब रात में पहले से बनाना, सिर्फ 2 Jan 2027 के बाद
25. Guide का final version
26. Final testing_agent + owner का sign-off

## Assumptions
- **Phone पर 50 reports:** बाकी लगभग 190 सिर्फ छिपेंगी, delete नहीं होंगी। Website पर सब पहले जैसी रहेंगी।
- **कई views वाले item** (जैसे Payments analysis, Expense family, Wallet expenses) phone पर एक report होंगे, अंदर view का चुनाव होगा।
- **50 में से जो phone पर अभी नहीं** (जैसे कोई book), वो website के उसी जवाब से जोड़ी जाएँगी। कोई नया हिसाब नहीं बनेगा।
- **Check everything** सिर्फ इन 50 पर चलेगा। पुराना तुरंत वाला check पुराने app versions के लिए रहेगा।
- **Export:** background export सिर्फ phone पर होगा। Website export को छुआ नहीं जाएगा (owner का फ़ैसला)।
- **दबाकर भेजना** सिर्फ phone के जवाबों पर लागू होगा। Website के जवाब वैसे ही रहेंगे।
- **Approval Workflow:** दोनों dates website और phone दोनों पर, default "As on"। Website पर बस इतना बदलेगा (testing-team वाला सुधार R-BUG-469)। Credit Analysis और Document Aging में सिर्फ "As on" ही रहेगा।
- **Phase 2 और 3 के तैयार जवाब** server पर बनेंगे। इससे website के जवाब भी जल्दी आएँगे, पर website की screens या numbers नहीं बदलेंगे।
- **Golden rules हर pocket में:**
  - कोई हिसाब, saved record या इतिहास नहीं बदलेगा।
  - सिर्फ soft delete होगा; database या collection कभी drop नहीं होगी।
  - Preview में लिखना सिर्फ ST7301 और WA2606 में। FU1750, JO2026 और LO2600 सिर्फ पढ़ी जाएँगी।
  - एक समय पर एक ही लिखने वाला batch चलेगा।
  - हर function 50 lines से छोटा; कोई file नहीं बढ़ेगी और lint findings नहीं बढ़ेंगी।
  - 2 Jan 2027 से पहले कोई रात का job नहीं चलेगा।
  - हर bug fix के बाद testing_agent से जाँच होगी।
  - Production को छुआ नहीं जाएगा; सिर्फ owner की हाँ पर deploy होगा।
- **खर्च वाली चीज़ें** (Redis, 1 लाख users के test का अलग environment) सिर्फ owner की हाँ के बाद होंगी।
