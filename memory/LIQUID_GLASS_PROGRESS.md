# Liquid Glass redesign — progress (plan: /app/plan/plan.md)
Baseline commit before redesign: 627ffbbf (use for lean_check --base).
Owner reference images (2026-12, private artifacts): aurora on deep navy, liquid-filled glass orbs as icons,
glass cards with top glow + rainbow bottom rim, glass tab track with clear lens droplet, red gel "Important" pill,
clear bubble icon row, glass bottom bar with centre bubble.

Foundation
- frontend/src/styles/glass.css (imported first in index.css): tokens per html[data-look], lg-card / lg-tint + k-* kinds,
  lg-pop (popups, light frosted both looks), lg-scrim, lg-drop (droplet), lg-gel, lg-orb, lg-bubble, lg-btn, lg-field, lg-sheet.
- Look: frontend/src/services/look.js (key sp-look, night default, event 'sp-look'); index.html sets data-look before paint;
  homeTheme.useHomeMode re-exported from look.js (Home/Insights 'dark'/'light'). Settings > Account has LookCard.
- Droplet: components/ui/droplet.jsx (measures [data-drop-on="true"] inside a ref'd .lg-drop-host).

Phases
- P1 Login: LoginPage.js (logic only) + components/auth/LoginGlass.jsx/.css; one screen, 2×2 tiles (LoginTiles), DemoToggle on phone.
- P2 Shell: Layout.js aside/header lg-bar lg-side, sidebar droplet, GLASS_PAGES (aurora) vs lg-sheet (data pages bright);
  ui/* popups -> lg-pop / lg-scrim (no !important so caller classes win).
- P3 Home: HOME_TOKENS glass (canvas var(--lg-aurora), translucent surfaces, tk.blur), HomeKpiCard/Panel lg-card + blur,
  GhostButton lens (LENS) + `drop` mode, range chips droplet track, QuickActions liquid orbs, Royal jewel cards see-through.
- P4 Status/Insights: GLASS_PAGES adds /company-report + Books; Theme FloatCard + CompanyReport local FloatCard get
  `lg-float` + --tint -> frosted crystal on glass pages (@media screen only; print unchanged); Grand Total `lg-grand` aurora.
  Insights: brushedMetal -> dark liquid glass, Elite glyph -> liquid orb, semantic accents (revenue cyan, cost coral,
  profit emerald, dues amber, salary violet, finance sky, income teal, materials lime, loans rose-gold).
- P5 Books: Dues/Universal navy heroes on aurora; light page wrappers (min-h-screen 160deg gradient) -> frosted sheet;
  rounded bg-white cards frosted. Mobile drawer uses --lg-bar-strong.
- Droplet gotcha: parent ref is attached AFTER child layout effects -> Droplet measures via its own span's parentElement.
- Build gotcha: new components with onClick/submit need controlPolicyManifest entries (scripts/missing-control-policies.cjs).
- P6 Home glass + logos (2026-12-20 night, base 2f375e40): owner "logo forcibly pasted lagta hai -> glass + halki boondein, same colours, transparent".
  Brand: public/brand/sitepe-wordmark.webp + sitepe-icon.webp = see-through cut-outs (rembg isnet, offline, script /tmp/brand_fix.py idea:
  alpha<48 -> 0, crop, drop beige smudge under the left blade). BrandLogo = lg-plate (ui/dew.css) + Dew droplets; callers pass only width.
  Company logo: companyLogo.fitOf -> 'cut' (see-through edge) | 'banner' (poster: feathered radial mask) | 'whole'; SidebarBrand = lg-plate + Dew,
  --art = logo url glows through (blur). KKT see-through file: public/brand/kkt-logo-glass.png (owner uploads it via Logo pill); source in memory/brand/.
  Home: PeriodLens.jsx (chips moved out of DashboardPage; spring lens .hp-lens + WAAPI `scale` stretch, reduced-motion off), ModeToggle = sliding lens
  (.hp-switch, Droplet testid home-theme-droplet, also on Insights), soft cards (tokens borderSoft/soft/panel in homeTheme; Panel, StatStrip, KPI card),
  Dew on KPI top rim, Royal silk frames, logo plates. CTA = gel. Local visual harness idea: playwright file:// page at DSF 2 (playwright chromium now in /pw-browsers).
  Parity: ui_home_glass_before/after (0 diff), ui_glass_before/after (only sidebar-company-logo: ST7301 now has the KKT glass logo; + home-theme-droplet).
