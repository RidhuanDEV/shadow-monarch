# Design Inspiration & Prompt Sources

Consulted automatically (see "Auto-consult" in [SKILL.md](../SKILL.md)) when a task designs a new page, header, hero, landing, or type pairing, so the user does not need to remember the names. It is a starting-point list, not a rulebook. Everything here is subordinate to `DESIGN.md` / the written brand identity and to the R-rules in [SKILL.md](../SKILL.md).

> Provenance: the original five rows (`jiro.build`, `header.design`, `recent.design`, `landdding.com`, `fontinlogo.com`) came from a public social post, not from a vetted audit. The curated UI/component rows (`21st.dev`, `ui.shadcn.com/examples`, `mobbin.com`) were added for React/Tailwind block composition and real app screen flows. Check each site's license and terms before reusing any prompt, code, or asset. Availability and content change; none of it was fetched or verified here.

## Sources

| Source | Description | Use it for |
| :--- | :--- | :--- |
| [21st.dev](https://21st.dev) | UI component & interactive block registry (React/Tailwind) | Component composition, card/toolbar/form structure, state treatments, and motion ideas |
| [ui.shadcn.com/examples](https://ui.shadcn.com/examples) | Curated app & dashboard block references with source | Dashboard layouts, data tables, sidebar/shell hierarchy, and settings screens |
| [mobbin.com](https://mobbin.com) | Real-world web & mobile product screen flows | Multi-step app flows, empty/loading/error patterns, and mobile navigation |
| [jiro.build](https://jiro.build) | 1,500+ design prompts for building websites with AI | Wording a prompt for a section type (hero, pricing, footer) |
| [header.design](https://header.design) | Header collection with prompts and source code | Header/nav structure, scroll and mobile-menu behavior |
| [recent.design](https://recent.design) | Web design gallery | Reference for layout rhythm and composition in a sector |
| [landdding.com](https://landdding.com) | Landing page showcase | Section order and narrative flow of a landing page |
| [fontinlogo.com](https://fontinlogo.com) | Fonts used in brand logos | Type pairing ideas tied to a brand tone |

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
