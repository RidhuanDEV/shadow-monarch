# DesignCraft MCP production

Use this for brochures, posters, booklets, magazines and other designed pages with the `designcraft` MCP server. Formal documents generated from a maintained source (SRS, BAST, manuals) belong to Shadow Doc: change the source there, not the layout file.

Observed on DesignCraft 0.23.0, headless, on 2026-12-22: document, text frame, preflight and page render. Lines marked **[docs]** were not executed.

## Before the first frame

1. Read [Visual direction and taste](../../shadow-design/references/visual-direction-and-taste.md) and write its five lines.
2. Fix the physical facts: trim size, page count, folding or binding, printer, colour mode, bleed. Page counts for stapled booklets are multiples of four.
3. Get final text first. Layout around placeholder text gets rebuilt.

All sizes are points: 1 mm = 2.835 pt. A5 is 419.53 × 595.28 pt; 3 mm bleed is 8.504 pt.

## Workflow

1. Create the document with trim size, margins and bleed. Use `facingPages` only for bound spreads.
2. Set a grid: columns and gutter for structure, body line spacing as the vertical rhythm.
3. Create paragraph styles for every text role before placing text. Avoid local formatting.
4. Put repeating items on the parent page.
5. Place text and images, then run `preflight.run` and `render_page` for every page.
6. Review each spread as one composition, then the whole sequence as thumbnails.

## Page typography

| Item | Start with |
|---|---|
| Printed body text | 10 to 12 pt; judge on a real-size print |
| Line spacing | 120% to 145% of the text size |
| Line length | 45 to 90 characters; narrower for columns |
| Paragraphs | First-line indent or space between, not both |
| Alignment | Left aligned unless hyphenation is set up; justified narrow columns make rivers |
| Levels | Three or four clearly different text sizes |

Vary the pace: a full image, a dense page, a quiet page. Keep captions beside their images. Fix single words or lines stranded at the top or bottom of a column.

## Traps

| Trap | What happens | Do instead |
|---|---|---|
| Text silently cut | Text longer than its frame just stops in `render_page`; the picture looks normal | Run `preflight.run`, which reported the overset characters, and check `overset` in `inspect_document` |
| Page numbering differs | `render_page` counts from 0; PDF export pages count from 1 **[docs]** | State which one you mean |
| Default margins and spreads | The starting document was US Letter with facing pages | Always set size, margins and spreads yourself |
| Selection after inserting | Text commands act on the current selection | Confirm the selection before `type.*` commands |
| Partial batch | Steps before a failure stay applied **[docs]** | Inspect before retrying |

## Verify before delivery

- [ ] Preflight has no errors on the final version
- [ ] Every page rendered and viewed; first and last lines compared with the source text
- [ ] Image resolution, bleed, safe margins, blacks and fonts follow [Color, print and optimization](color-print-and-optimization.md)
- [ ] Names, dates, prices, phone numbers and QR codes checked against the source; QR codes scanned
- [ ] PDF settings match the printer's written specification; `x4` is a common starting standard **[docs]**
- [ ] Digital PDFs are tagged and then checked with the PdfCraft playbook in Shadow Doc
- [ ] Printed proof reviewed, or marked `NOT_RUN`

## Sources

- [Practical Typography](https://practicaltypography.com/summary-of-key-rules.html) by Matthew Butterick: text size, line spacing and line length (read through search results; the site timed out)
- Anthropic `canvas-design` skill: margins, breathing room and restrained text on single-page art; ideas only
