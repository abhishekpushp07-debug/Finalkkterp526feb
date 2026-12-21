# Phase 81 — Delight moments (25 pockets)

Goal: owner: "Make it entertaining. Make it so that strength comes back for it" — the app should feel alive and rewarding to open every day, without inventing any data or changing any figure. Small, tasteful, liquid-glass moments; all respect reduce-motion and stay light on Android. Context `../overview.md`, phases 79–80.

Version: phase-81.

## Functional requirements
- REQ-1280 [always] The system shall greet on Home by time of day — "Suprabhat" (4–12), "Shubh dopahar" (12–16), "Shubh sandhya" (16–20), "Shubh ratri" (20–4) — with the person's name from the website profile.
- REQ-1281 [event] When the Checking pending count from the website becomes 0, the system shall show a one-time droplet-burst celebration with "Sab check ho gaya" and a light haptic (native).
- REQ-1282 [event] When the person pulls to refresh, the system shall show a liquid droplet that stretches with the pull and splashes on release.
- REQ-1283 [event] When a report is pinned, the system shall animate a small bubble flying to the Home pinned row position (or a bubble pop in place if Home is not visible).
- REQ-1284 [event] When a file (Excel/PDF/CSV) is ready, the system shall show a ripple on the file chip and a light haptic.
- REQ-1285 [always] The system shall give empty states (no results, nothing pending, no pins) a small glass illustration and a kind line, keeping the website's own empty text when sent.
- REQ-1286 [event] When the app opens from Darshan, the system shall play a short (≤ 900 ms) diya-glow fade into Home, once per open.
- REQ-1287 [always] The system shall give tab switches and the "+" bubble a gentle spring and light haptic (native).
- REQ-1288 [state] While reduce-motion is on, the system shall replace every delight animation with an instant change (haptics still allowed).
- REQ-1289 [always] The system shall not show any number, count or comparison the website did not send. (no streaks, no invented stats)

## Quality requirements
```
Q-1280 Tag: Feel.Delight
       Scale: owner says "maza aaya / achha laga"
       Meter: human
       Must: yes   Plan: yes
Q-1281 Tag: Speed.Overhead
       Scale: extra ms on Home first paint from delight features
       Meter: browser trace, 10 opens
       Must: ≤ 50   Plan: ≤ 20
Q-1282 Tag: Speed.Scroll
       Scale: All Reports fps 4× CPU
       Meter: fps script
       Must: 50   Plan: 55
Q-1283 Tag: Trust.NoInventedData
       Scale: on-screen numbers not traceable to a website answer
       Meter: DOM scan vs answers
       Must: 0   Plan: 0
```
