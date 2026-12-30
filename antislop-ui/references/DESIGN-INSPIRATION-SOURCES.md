# Design Inspiration & Prompt Sources

Consulted automatically via live `search_web` / browser lookup (see `shadow-design/SKILL.md` First-Initial Design Interview and `antislop-ui/SKILL.md`) when a project sets up its initial design system or designs a new page, header, hero, landing, palette, or type pairing. On a project's **first initial design setup**, present ALL relevant galleries below as a **multi-select `ask_question`** so the user chooses which internet sources the agent must query before generating tokens or layouts. Everything here is subordinate to `DESIGN.md` / the written brand identity and to the R-rules in [SKILL.md](../SKILL.md).

> Provenance: the original five rows (`jiro.build`, `header.design`, `recent.design`, `landdding.com`, `fontinlogo.com`) came from a public social post, not from a vetted audit. The curated palette, typography, and UI/component rows (`colorhunt.co`, `coolors.co`, `realtimecolors.com`, `fontshare.com`, `fonts.google.com`, `21st.dev`, `ui.shadcn.com/examples`, `mobbin.com`) were added for curated color tokens, verified type pairings, React/Tailwind block composition, and real app screen flows. Check each site's license and terms before reusing any prompt, code, or asset. Availability and content change; always verify via live `search_web` and run `antislop-human/contrast-check.py` on every chosen palette pair.

## Sources

| Source | Category | Description | Use it for |
| :--- | :--- | :--- | :--- |
| [colorhunt.co](https://colorhunt.co) | Palette | Curated 4-color palettes with hex codes | Starting brand/accent + slate/neutral palette discovery (always calibrate to WCAG 2.2 AA Light & Dark in `tokens.css`) |
| [coolors.co](https://coolors.co) / [realtimecolors.com](https://realtimecolors.com) | Palette | Interactive palette generator & live UI contrast preview | Validating surface/text/accent harmony before locking `tokens.css` |
| [21st.dev](https://21st.dev) | Components | UI component & interactive block registry (React/Tailwind) | Component composition, card/toolbar/form structure, state treatments, and motion ideas |
| [ui.shadcn.com/examples](https://ui.shadcn.com/examples) | App & Dashboard | Curated app & dashboard block references with source | Dashboard layouts, data tables, sidebar/shell hierarchy, and settings screens |
| [mobbin.com](https://mobbin.com) | UX Flows | Real-world web & mobile product screen flows | Multi-step app flows, empty/loading/error patterns, and mobile navigation |
| [fontshare.com](https://www.fontshare.com) / [fonts.google.com](https://fonts.google.com) | Typography | Open-license display, UI sans, and monospace fonts | Pairing `H1`/`H2`/`H3`/`Body`/`Mono` type scales with explicit px/rem hierarchy |
| [fontinlogo.com](https://fontinlogo.com) | Typography | Fonts used in brand logos | Type pairing ideas tied to a brand tone |
| [header.design](https://header.design) | Navigation | Header collection with prompts and source code | Header/nav structure, scroll and mobile-menu behavior |
| [recent.design](https://recent.design) | Visual Rhythm | Web design gallery | Reference for layout rhythm and composition in a sector |
| [landdding.com](https://landdding.com) | Landing Pages | Landing page showcase | Section order and narrative flow of a landing page |
| [jiro.build](https://jiro.build) | Section Briefs | 1,500+ design prompts for building websites with AI | Wording a prompt for a section type (hero, pricing, footer) |

For broader reference galleries (including `pageflows.com`, `godly.website`, `awwwards.com`, `land-book.com`, and `dribbble.com`), see `shadow-monarch/reference/UI_UX_Design_Knowledge_Base_v2_Art_Direction_Web_Mobile_ID.md` §24.3–24.5.

## How to use a reference

1. **Write the brief first.** Audience, one primary action, brand tone, and the MOTION / RHYTHM dials. Browse only after that, otherwise the reference sets the brief.
2. **Extract patterns, not pixels.** Note the structural decision (why the nav collapses where it does, what leads the hero, how sections vary in density). Do not copy layout, copy text, or imagery.
3. **Collect 2-3 references max.** More produces an average of everything, which is the default AI look this skill exists to prevent.
4. **Re-run the filters on the result.** A borrowed pattern still has to pass R-05 (no template repetition), R-01 (no default palette), the contrast and focus rules, and the R-40 media/LCP gate.
5. **Rebuild with project tokens.** Colors, type scale, radius, and spacing come from the project's semantic tokens, never from the reference.

## Prompts pulled from a gallery

- Treat a downloaded prompt as a draft. Replace every placeholder name, number, and claim with real or clearly labelled placeholder content (R-17, R-18, R-38).
- Strip decorative emoji, fake metrics, and stock testimonials the prompt may introduce (R-04).
- Record the source URL in the PR or handoff note when a specific pattern was adapted.

## Do not

- Do not clone a page or reproduce a brand's logo, wordmark, or proprietary font without a license.
- Do not cite a source as proof that a pattern converts or is accessible. Measure it.
- Do not let a gallery screenshot override accessibility, keyboard, or breakpoint requirements.
