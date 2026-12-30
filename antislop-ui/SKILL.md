---
name: antislop-ui
description: "Use when refining component colors, typography, spacing, alignment, motion, or visual hierarchy. Not for UX flows (/shadow-design)."
allowed-tools: Read Write Edit Glob Grep
---
# antislop-ui

> Anti Slop: Rules for AI Coding Agents. UI & Visual skill

> Part of the antislop system. Read together with `antislop.md` (the core). This skill deep-dives the UI/visual concern: color, layout, components, decoration, structural flow, and motion. It references core rules by number and never duplicates or renumbers them. Load it when the task builds or edits a website, web app, or any interface.

## How to use this skill

- Load together with `antislop.md` whenever the task is UI or visual work. The core holds the mechanism (the purpose test, the three tiers, the Delivery Gate); this skill holds UI-specific depth.
- Every entry has the same shape: **Tell** (the pattern), **Why** (why it reads as slop), **Fix** (what to do instead), with the governing core rule cited as R-XX.
- The Delivery Gate in the core remains the gate. The "UI Skill Checklist" at the end of this file is the UI-specific supplement to run alongside it.
- **First-initial design interview & live internet inspiration.** When a project has no approved `DESIGN.md` / `tokens.css` yet (or enters a ground-up redesign with unconfirmed tokens), **ask the user first via `ask_question`** for: (1) palette & token source (e.g. `colorhunt.co`, brand hexes, `coolors.co`, `realtimecolors.com`), (2) font pairing and explicit heading/text sizes (`H1`, `H2`, `H3`, `Body`, `Caption`, `Mono`), (3) **multi-select** inspiration galleries (`Color Hunt`, `21st.dev`, `ui.shadcn.com/examples`, `mobbin.com`, `header.design`/`landdding.com`/`recent.design`, `fontshare.com`/Google Fonts/`fontinlogo.com`, `awwwards.com`/`dribbble.com`), and (4) 100% custom component + Light/Dark theme policy. Then **actually run `search_web`** against every selected internet source in [references/DESIGN-INSPIRATION-SOURCES.md](references/DESIGN-INSPIRATION-SOURCES.md), extract patterns rebuilt on semantic tokens (`0` hardcoded hex/rgb outside `tokens.css`), and state in one line which URLs were consulted (or note explicitly if offline/blocked — never invent what a source contains). Skip the interview for small edits inside an already-approved design system, but still re-read `DESIGN.md` and `tokens.css` after any context compaction or backend -> UI phase jump.

## Visual & Color

### Generic Blue-Purple Gradient

- **Tell:** blue-to-purple, blue-to-cyan, or purple-to-pink gradients used as the primary color treatment, or a full-page colored glow.
- **Why:** the most over-represented color treatment in training data. It signals "no brand identity", not "our palette", and marks the design as AI-generated at a glance.
- **Fix:** pull the palette from `DESIGN.md` or the product's own identity. Keep a gradient only as a hierarchy function with the reason written down (R-01). A gradient separating one level from another is craft; the same gradient on every section is a default.
- **The same default family:** harsh or rainbow gradients, purple-and-black schemes, neon or pastel palettes, and blurred radial orbs behind the hero. They are the same tell wearing different clothes: color from the model's default, not from the brand. All of them are FORBIDDEN as defaults without purpose (R-01).

### Excessive Glassmorphism

- **Tell:** blur/backdrop-filter on the navbar, cards, modals, and sidebar at the same time.
- **Why:** blur removes texture and sits every surface in the same frosted layer, flattening hierarchy. When every surface is glass, nothing is foreground.
- **Fix:** treat glass as an accent, not a character trait. Dose cap: at most 1-2 elements (R-10). The surface that needs the attention gets the glass; everything else stays solid.

### Excessive Border Radius

- **Tell:** every element is pill-shaped: buttons, inputs, cards, badges, modals.
- **Why:** uniform pill shapes erase the visual language of "this is an input, this is a card". Radius becomes decoration instead of a hierarchy tool.
- **Fix:** set a small set of radii in the design system and apply them deliberately (R-11). One generous radius on the primary CTA reads as intentional; the same radius on every element reads as a default.

### Overly Soft Shadows

- **Tell:** every component carries a large shadow, so the whole page feels like it is floating.
- **Why:** when everything is elevated, elevation communicates nothing. The page loses its ground plane and becomes generic softness.
- **Fix:** use shadow as an elevation marker only, and write the elevation reason down (R-12). Most elements should sit flat; the one or two that need to lift above the page carry the shadow.

### Glow Everywhere

- **Tell:** glow on cards, buttons, icons, badges, backgrounds, and borders simultaneously.
- **Why:** glow is an attention amplifier. Applied everywhere it amplifies nothing, and it is one of the fastest ways to look "made by AI".
- **Fix:** reserve glow for a maximum of 1-2 important elements as a focus accent (R-13). Everything else stays matte.

### Background Grid

- **Tell:** grid squares, blueprint lines, graph paper, dot grids, or thin repeating lines behind content.
- **Why:** it is a default way to make a flat page feel "technical" without doing any real work. It reads as texture without intent.
- **Fix:** use texture or pattern only when it genuinely supports the product's identity, with the reason written down (R-07). A real identity motif (core Part 3) beats a stock grid every time.

### Dark Mode Default for No Reason

- **Tell:** the whole page is dark simply because it looks "tech", with no branding consideration.
- **Why:** dark is a decision, not a default. Forcing it reads as following a trend, not serving the product.
- **Fix:** choose the theme from brand identity, product type, and audience (R-21). Developer and creative tools have legitimate reasons for dark; a content-first product usually does not. If there is no strong reason for a fixed theme, build a working light/dark toggle.

### Too Many Colors in the Palette

- **Tell:** 5-7 different colors on one page with no clear design system.
- **Why:** a scattered palette has no hierarchy. When every element can be any color, nothing is distinguished.
- **Fix:** cap the active palette at 2-3 core colors + 1 accent (R-29), and let one of the cores be the neutral base. Restraint is what makes the accent land.

### Excessive Accent Color

- **Tell:** one accent color on buttons, icons, badges, links, lines, backgrounds, and glows at once.
- **Why:** the accent stops being an accent the moment it is everywhere. It becomes just another color, and the design loses its focal point.
- **Fix:** the accent belongs at the key moment only (one deliberate accent, core Part 3). Zero accents is sterile; an accent everywhere is slop. Choose the one or two places it matters.

### Sterile Default

- **Tell:** flat white or near-white, thin grey borders, small radius, no texture, generic font, no identity.
- **Why:** this is the "safe" result of over-filtering without direction. It is not slop, but it is not design either: it is a void where a design should be.
- **Fix:** this is a direction problem, not a filter problem. Add `DESIGN.md` or resolve the Design Read (core Part 3), then raise the liveliness dials. The fix is never more bans; it is state the purpose and add energy.

## Structural & Flow

### Dead Navigation

- **Tell:** navbar links to pages or sections that do not exist.
- **Why:** dead links are a broken promise. They break trust the moment a user clicks them.
- **Fix:** every navigation item must have a real destination (R-24). If a feature is not built, leave it out, or label it "Coming soon" clearly. The navbar reflects content that actually exists.

### Non-Functional Controls

- **Tell:** buttons do nothing, dropdowns won't open, forms cannot submit.
- **Why:** the visual is finished but the behavior is not. This is the difference between a mockup and a product.
- **Fix:** every interactive element has real behavior, or it is removed (R-26). If an element genuinely cannot have a destination, ship a clear `// TODO` plus a visible "Coming soon" label, or do not ship it.

### Sections That Fill a Template

- **Tell:** a section exists because "every AI landing page has one", not because the content needs it.
- **Why:** template sections are content without purpose. They add length and remove focus.
- **Fix:** every section earns its place from the product's content (C-3). Remove sections that only fill a template. A page with fewer, purposeful sections is stronger than a page with all the defaults.

## Direction before layout

Direction is not optional for shippable UI. Check for `DESIGN.md` or `design.md`, or an explicit reference, before building. Linux and macOS are case-sensitive, so check both names. When both exist, `DESIGN.md` wins.

- **With direction:** follow it and apply the rules in this skill as a filter. When `design.md` carries a measured `:root` CSS token block from `antislop-pixel`, use those custom properties directly for colors, typography, radii, shadows, and spacing instead of re-approximating values by eye.
- **Without direction:** ask once whether the user has a `DESIGN.md`, a `design.md`, a reference, or none.
  - If the user gives a reference (screenshot, live link, or recording) and wants it built, offer `antislop-pixel` once. It builds a new page or section from that reference, or extracts a `design.md` for a redesign.
  - If the user declines `antislop-pixel` or has no reference, continue without it. The result is labelled a draft without direction under R-37, and it is not a shippable deliverable.
- **Never force `antislop-pixel`.** It only runs when the user provides a reference and agrees to it. Reference-direct redesign of an existing site is not supported: use `design.md` first, confirm, then rebuild.

## Pattern groups

Load the one group that matches the screen; do not load all of them.

| Patterns | Load |
| :--- | :--- |
| Landing and page layout patterns (landing pages, marketing sections, pricing, footers) | [references/LANDING-PATTERNS.md](references/LANDING-PATTERNS.md) |
| Decorative element patterns (icons, badges, arrows, stripes, status dots, display type, illustrations) | [references/DECORATIVE-PATTERNS.md](references/DECORATIVE-PATTERNS.md) |
| App and dashboard patterns (dashboards, admin panels, tables, signed-in views) | [references/DASHBOARD-PATTERNS.md](references/DASHBOARD-PATTERNS.md) |
| Motion, performance and page basics (animation, media loading, third-party scripts) | [references/MOTION-PERFORMANCE.md](references/MOTION-PERFORMANCE.md) |

## UI Skill Checklist

Run these alongside the core Delivery Gate when the task is UI work. All answers must be **yes**:

- [ ] Is the palette derived from `DESIGN.md` or a written brand identity, not the default gradient set? (R-01, R-29)
- [ ] Is the accent used at the key moment only, not spread across every element? (core Part 3, one deliberate accent)
- [ ] Is the copy free of decorative emoji scattered through headings, bullets, and buttons? (R-04)
- [ ] Do section compositions vary according to the declared RHYTHM dial instead of repeating one template? (R-05)
- [ ] Is the layout free of the default AI shapes: bento-grid mosaic, fake terminal window, three pricing columns, and left-edge color stripes with no meaning? (R-05, R-01)
- [ ] Is the space above the H1 clear of a pill badge holding a label the headline already says? (R-09)
- [ ] Does every navigation item and interactive element have a real destination or behavior, or a visible "Coming soon" label? (R-24, R-26)
- [ ] Does motion follow the declared MOTION dial and serve a written purpose, with no endless loops? (R-19)
- [ ] Is glass, glow, shadow, and radius used at their dose caps, not as a page-wide default? (R-10, R-11, R-12, R-13)
- [ ] Is every colored dot and status light marking a real state, with no decorative glow or endless pulse? (R-13, R-19, R-31)
- [ ] On an app screen, is the layout built around the decision the user makes there, rather than the sidebar plus stat row plus chart plus table default? (C-3, R-20)
- [ ] Is every number, delta, feed entry, and table row real or a labelled placeholder, with no invented metrics? (R-17, R-18, R-38)
- [ ] Do empty form fields and table cells stay empty or carry honest placeholders (Your Name, email@example.com) instead of fake-looking data (John Doe, johndoe@example.com)? (R-23, R-38)
- [ ] Do the empty, loading, and error states name the cause and the next action instead of saying "No data"? (R-27)
- [ ] Does the page hold up at every breakpoint, theme, and state, and pass keyboard-only use? (R-03, R-34, C-4)
- [ ] Do all custom components consume the project's semantic theme/design tokens (`0` hardcoded hex/rgb/hsl/oklch literals outside token files and `0` unthemed OS `<select>`/date/color popups even inside `components/ui/`, verified by `ui_primitive_check.py`), and do all enabled buttons/controls show `cursor: pointer` + visible `hover`, `active`, `:focus-visible` (3:1), and `disabled` (`cursor: not-allowed`) states? (R-25, R-32, R-34, R-39)
- [ ] For UI feature builds or redesigns, was a **closed-loop live browser PNG inspection** completed (`1440px`, `768px`, `390px`, Light & Dark — never relying on `jsdom`/`tsc` alone), with `contrast-check.py` executed on every token pair and any visual defect fixed and re-rendered? (R-03, R-25, R-34, R-35)
- [ ] Is every media element sized, the hero image in the HTML with `fetchpriority="high"` and not lazy, no third-party script blocking render, and every reported metric actually measured? (R-40, R-36)

## Reference Guide

| Topic / Artifact | Load Reference |
| :--- | :--- |
| Core Web Vitals Thresholds (`LCP`, `INP`, `CLS` Field Measurement) | [references/CORE-WEB-VITALS.md](references/CORE-WEB-VITALS.md) |
| Production Web Baseline Checklist (Doctype, HTTPS, Pinned Scripts, Secrets) | [references/WEB-BASELINE.md](references/WEB-BASELINE.md) |
| Design Inspiration & Prompt Sources (Brief-First, Pattern Extraction, Licensing) | [references/DESIGN-INSPIRATION-SOURCES.md](references/DESIGN-INSPIRATION-SOURCES.md) |
| Keep-Lean UI Filter Evaluation Suite & Boundary Red Flags | [evaluations.md](evaluations.md) |

## Borrowed: antislop-pixel

[antislop-pixel](references/external-upstreams/antislop-pixel/SKILL.md) (from `miqdadbadjuber/anti-slop`, MIT) builds a new page or section from a screenshot, link or recording, or extracts a `design.md` from it.

**Our rules win.** Offer it only when the user supplies a reference they may use; never copy another site's branding, text or images. It needs Python packages, a Playwright browser and `ffmpeg`: installing any of them needs the user's permission. Load only public pages or local files the user named.
