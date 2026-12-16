# Phase 34 — Security and privacy audit

Master plan · pockets 351–375 · Mode S (snapshot/offline; live parts only when preview awake). Rules: no figure/rule/flow change; each fix its own pocket; offline suite + unit tests stay green; release growth recorded.

## Pockets
1. Storage audit: SecureStore/sessionStorage keys and values (only device key or {code, phone}, theme)
2. Memory audit: token never persisted; cleared on Darshan/sign out/unlink
3. Log audit: no token, PIN, phone, amounts in console/logs in release
4. Recents/screenshot privacy: Darshan view in recents; FLAG_SECURE decision documented (no change without owner)
5. Clipboard: only company code copy; nothing else
6. Deep links/intents: none exposed or all safe
7. Release config: allowBackup=false, cleartext off, debuggable off, minimal permissions
8. Network: HTTPS only; release host only sitepe.app
9. Dependency review (prod deps) and licences list
10. Error lines never echo secrets
11. Session rules recap test (2-min away, 401, 451, unlink, emergency lock)
12. Quick PIN disguise review (no timing/visual leak)
13. Rate-limit/lock lines only on visible sheet
14. Files/exports: cache cleanup after share
15. Web preview build: no secrets in bundle
16. SECURITY.md report
17. Fix pockets
18. Fix pockets
19. Fix pockets
20. Fix pockets
21. Fix pockets
22. Fix pockets
23. Fix pockets
24. Re-check
25. Wrap-up

## Functional requirements
- REQ-780 [always] The system shall store no PIN, token or business data on the phone.
- REQ-781 [always] The system shall keep the offline suite and unit tests passing after every pocket.

## Quality requirements
```
Q-780  Tag: Phase34.Findings
       Scale: open findings at phase end
       Meter: phase report doc
       Must: 0 critical
       Plan: 0
```
