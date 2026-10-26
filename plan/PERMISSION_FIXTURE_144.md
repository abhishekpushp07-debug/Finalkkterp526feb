# Final permission UI contract — no real external funds

No active XX0000 BG exists; all previous real BG fixture journeys are closed.
Do not reopen them. If active-row DOM proof requires a source, create at most ONE
`PHAUD144 Permission BG` via native `/api/fd-bg/bg`, using PHAUD124 existing site
`6f0fab95-ecff-4c3a-bb12-21c0dcaaad6a` and bank
`9d866707-c163-4030-9a3b-cb78f03bbcc1`. Amount100, dates2029-05-01→2029-06-01,
no linkedFD and no charges. Complete create→permission UI inspection→native close.

Proof: activeBG liability rises100 while active and returns to original after
close; actual bank position/expense/payment/FD cash sources unchanged throughout;
source+audit retained CLOSED. No charge-save clicks. Freeze manifest once; reruns
must verify closed fixture, not create copies. Never silently alter snapshots.

Single owner and single employee login only, memory tokens reused through grant
changes and normal page reloads. Restore RBAC126 grants/sites in finally. Optional
personal saved filter uses actual source-site filters, saves→applies→deletes through
its own user's APIs; delete even on test failure. No account changes.

New fixes under final test: BG optional bank dropdown403 no longer discards its
authorized read list; AddCharge create and CloseBG edit keys explicit on both
outer command and form/submit controls. Wallet toggle edit; savedfilter create,
Enter,delete; dashboard widget personal edit. Inline keyboard handlers reviewed.