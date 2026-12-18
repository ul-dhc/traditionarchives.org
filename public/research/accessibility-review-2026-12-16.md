# Tradition Archives: accessibility improvements and focused review

Review date: 16 December 2026. Local preview: http://127.0.0.1:4173/previews/resource-catalogue/

## European standard used as a reference

The European Commission's current [standards and harmonisation guidance](https://digital-strategy.ec.europa.eu/en/policies/web-accessibility-directive-standards-and-harmonisation) identifies **EN 301 549 V3.2.1** as the version cited for the Web Accessibility Directive. Its web requirements use WCAG 2.1 Level A and AA. EN 301 549 also includes applicable requirements beyond WCAG; passing selected WCAG checks is not a full EN conformity assessment.

ETSI has published [EN 301 549 V4.1.1 (September 2026)](https://www.etsi.org/deliver/etsi_en/301500_301599/301549/04.01.01_60/en_301549v040101p.pdf), incorporating WCAG 2.2. Publication and citation in the EU Official Journal are different steps. [The Commission's AccessibleEU update](https://accessible-eu-centre.ec.europa.eu/content-corner/news/european-accessibility-standard-en-301-549-has-been-updated-2026-09-07_en) explicitly describes that distinction. The Commission's harmonisation guidance consulted for this review still lists V3.2.1. Check the citation again before a formal compliance statement or publication review.

This implementation uses the web requirements of V3.2.1 as a reference and includes selected additional improvements informed by WCAG 2.2. This is a focused engineering review, not certification or a declaration of full compliance.

## Changes implemented

- One appearance control cycles Light → Dark → High contrast → Light. Only A+ and that one appearance button are shown. Its official Lucide icon indicates the next mode; title and accessible name identify current and next mode.
- Preference persists across pages/reloads in one appearance setting. Legacy theme/contrast settings are migrated; OS `prefers-contrast: more` is respected when no explicit site preference has been saved. Early preference restoration reduces a flash of the other palette.
- The high-contrast mode uses black/near-black surfaces, white text and light teal links. Light and standard dark remain the other two choices. Section backgrounds, contacts, tag borders and the resource dialog were checked against overriding theme styles.
- Reading controls retain 44 × 44 CSS-pixel hit areas. No boxed A+, no Pause motion button and no default font increase.
- Stronger keyboard focus outline, with a second separating edge. Skip-to-content now sits above the sticky header.
- In the optional high-contrast mode, links inside prose/resource descriptions receive underlines and hover fading is removed. Default-mode link styling remains unchanged.
- Windows/other forced-colours support uses system focus colour; existing reduced-motion handling remains in place.

## Checks actually performed

| Check | Result and extent |
| --- | --- |
| Syntax/build | `site.js` syntax checked; Python source compiled in memory; all three site builders ran successfully. `check_site.py`: 46 pages, 2369 local URLs/anchors checked. |
| Reading preferences | High contrast toggles with accessible name, pressed state and polite status. Light/dark icon changes between moon/sun; preferences survived reload and navigation. A+ cycles default/large/largest/reset. |
| Palette calculation | Explicit high-contrast palette pairs: light primary 18.88:1, muted on grey 11.29:1, accent on grey 7.22:1; dark primary 21:1, muted on near-black 12.94:1, accent on near-black 14.63:1. These are selected palette calculations, not an exhaustive audit of every rendered pixel/state/image. |
| Live colours | Computed styles checked on homepage body/news/about/contacts, news tags/filters and resource dialog; corrected theme specificity that initially overrode high-contrast surfaces/borders. |
| Keyboard | Tab reveals skip link above header; Enter activates it and the next Tab reaches main content. Enter opens archive and news disclosures and reveals copy-link controls. Visible outline confirmed. Escape closes mobile menu and returns focus to menu button. |
| Dialog | Resource details expose a named dialog, focus enters the dialog; Escape closes it and restores focus to the originating card. Dialog text remains reachable by vertical scrolling at enlarged zoom. |
| Native browser zoom | Chrome 200% zoom verified through native browser controls: 1470-pixel window becomes a 735-CSS-pixel content viewport. Homepage and resource catalogue had no horizontal page overflow, also with A+ at 125%. Native browser zoom restored to 100%. |
| Narrow reflow | Tested 390px mobile menu and 320px content viewport. Homepage, news, archives, digital resources and datasets showed no horizontal page overflow. At 320px, enlarged-text checks covered news/archives/resources; final default-text checks covered homepage and datasets. |
| Mobile menu | Compact closed header; expanded navigation reveals all six links and three reading controls. Controls remain visible; header can scroll vertically when necessary. The final appearance-control refinement reduces the three controls tested initially to two. |
| Map alternative | Archive list provides searchable, expandable descriptions and external links without requiring map use. Searching “Latvian” returned two archives; switching to map retained the same results and the list. Map has labelled zoom buttons and marker names. |
| Reduced motion | Source inspection confirmed `prefers-reduced-motion` rules remove smooth scrolling/transitions and the network graph pauses its animation for that preference. No OS preference was changed and no runtime OS-mode emulation was claimed. |
| Restoration | Ended with light theme, standard contrast, default text scale, 100% browser zoom, and viewport override reset. Temporary QA tab closed. |

## Remaining limits before a full accessibility assessment

A complete EN 301 549 review should still cover every page/state and applicable clause, representative screen-reader testing (for example VoiceOver and NVDA), all text/non-text contrast pairs, image descriptions and source media, downloadable PDF/document accessibility, any audio/video alternatives, external embeds, touch gestures and map interactions, and operating-system forced-colour/reduced-motion behaviour. Actual users with different visual and motor needs should evaluate the optional palette and controls. A high-contrast toggle is an additional preference; it does not replace an accessible default design.

## Supporting references

- [W3C: minimum contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
- [W3C: enhanced contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-enhanced.html)
- [W3C: visible keyboard focus](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html)
- [W3C: target size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html)
- [European Commission: changes and requirements beyond WCAG](https://digital-strategy.ec.europa.eu/en/policies/latest-changes-accessibility-standard)

## Focused follow-up: single appearance control

After the initial review, the separate contrast button was removed at the user's request. Browser verification confirmed exactly two reading controls (A+ and appearance), the Light → Dark → High contrast → Light cycle, current/next accessible names, next-mode Lucide icons, and persistence after reload and navigation. The three-state control has no boolean aria-pressed state. A focused isolated JS check additionally covered legacy preference migration, the OS default, and explicit-choice precedence over OS preference.

Category colours are shared by homepage and news page and remain distinct in high contrast. Computed text/background ratios for the six categories were 8.11–8.17:1 in high contrast and 5.19–5.74:1 in light mode. Thin outlines remain visible. At the end, Light mode was restored; no viewport or zoom setting was changed during this focused follow-up. The parent build verified 47 pages and 2400 local URLs/anchors.
