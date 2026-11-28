# Deep Audit — API contract audit (owner ne baad ke liye rakha, 2026-11-29)

Owner ka faisla: **"Abhi nahi, memory me rakho, naam do Deep Audit."** Live ki errors bhi baad me padhni hain ("baad me haan, live bhi").
Jab owner kahe "Deep Audit shuru karo", tab yahin se shuru hoga. Pehle owner se ye pucha jaayega:

1. **Kitna gehra:** (a) poori route list apne aap + paise, haq, Checking, reports, files aur login wale hisson ki gehri jaanch (sujhaav), ya (b) har route ki gehri jaanch.
2. **Galat data bhej kar jaanch:** sirf Test company (ST7301) me, ya bilkul nahi (sirf code padh kar aur bina save wale calls). Owner ne abhi "abhi nahi" kaha hai.
3. **Live ki errors:** owner ne "baad me haan" kaha hai. Sirf padhna, Live par kuch nahi badlega.

## Niyam (owner ke)
- Sirf problems dhoondhni hain. Code nahi badalna. Pehle discussion.
- Har problem ko is kram me baantna: **urgent, high risk, risk, low risk, ignorable**.
- Har problem ke saath: endpoint, use karne wali screen/service, sahi contract kya hona chahiye, aur asal me kya hota hai.
- Chhote, alag pockets. Jo bana hai uske prati bahut sambhal kar.

## Owner ka diya hua prompt (jyon-ka-tyon saar)

Act as a Principal Full-Stack Engineer specialising in API contract design, runtime validation and backward compatibility. Audit the actual contracts between frontend, backend, database-facing services and third-party integrations. Identify mismatched assumptions, inconsistent response formats and changes that can silently break existing functionality.

**STEP 1 — Inventory API contracts:** every internal API route and server action; which frontend components and services consume each; request methods, parameters and body schemas; response structures and expected status codes; types and runtime validators; duplicated API type definitions.

**STEP 2 — Detect contract mismatches:** declared types vs actual runtime responses; fields that can be missing, null or oddly formatted; inconsistent naming; number, boolean, date and identifier serialization; different shapes for similar operations; unsafe assumptions that hide runtime mismatches.

**STEP 3 — Audit error responses:** error formats and status code consistency; validation errors vs server failures; success responses despite partial failures; client behaviour for malformed/unexpected responses; retryable vs permanent failures; sensitive internal details leaking in error messages.

**STEP 4 — Compatibility and change safety:** fields/endpoints used by many consumers; effect of removed or renamed fields; older browser sessions after updates; optional fields and defaults; hardcoded frontend assumptions about ordering or structure; third-party integrations depending on undocumented behaviour.

**STEP 5 — Contract tests (test or propose):** valid and invalid payloads; missing required fields; null or unexpected response values; empty arrays and objects; unsupported HTTP methods; backward-compatible changes; older client requests vs newer server responses; unexpected third-party payloads. Recommend shared schemas and contract testing where appropriate.

**Rules:** don't assume types validate runtime data; don't silently change public response formats; don't remove fields without identifying consumers; don't expose database internals to simplify frontend types; don't write tests that only confirm the same wrong assumptions; don't modify external integrations without checking their contracts.

**Final deliverable:** 1) endpoint and consumer inventory; 2) request/response contract map; 3) confirmed frontend-backend mismatches; 4) runtime validation gaps; 5) inconsistent error handling; 6) backward compatibility risks; 7) exact fixes and automated contract tests — sab urgent / high risk / risk / low risk / ignorable me baant kar.
