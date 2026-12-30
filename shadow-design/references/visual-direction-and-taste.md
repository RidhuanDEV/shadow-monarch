# Visual direction and taste

Use this before drawing any new screen, logo, page or poster that has no approved design system. It turns a vague brief into choices that belong to one subject. On a project's **first initial UI/design setup**, first run the **Mandatory First-Initial Design Interview** in `shadow-design/SKILL.md` (`ask_question`: palette source such as Color Hunt, font family + explicit `H1`/`H2`/`H3`/`Body`/`Caption`/`Mono` px scale, multi-select internet inspiration galleries for `search_web`, and custom component/theme policy). When a brand, `DESIGN.md` or reference exists, follow that first and use only the review section here.

An automated score cannot stand in for this work. In a test on 2026-12-22, a purple gradient card with the headline "Unlock seamless productivity" scored 88 out of 100 in FigCraft's audit, and 98 after auto-fix. It still looked like every other generated card.

## 1. Write the direction in five lines

1. **Subject and moment.** Who looks at this, where, and what do they need in the first two seconds? "A customer walking to the counter needs the pickup time" is usable. "A modern coffee app" is not.
2. **Material from the subject.** List five concrete things from its world: objects, places, light, tools, words people there really use. Shape, colour and copy come from this list.
3. **One memorable element.** Name the single thing that carries the design. Everything else stays quiet.
4. **Palette with jobs.** Four to six colours, each with a role: ground, text, main surface, accent, state. A colour without a job is removed.
5. **Type with jobs.** One or two families, and the few sizes needed. Contrast between levels should be obvious, not a two-pixel difference.

## 2. Check against the default

Ask: would I have produced this for a different client in the same category? If yes, change the part that is generic. Common defaults to question:

- Purple-to-blue gradients, glow, glass, or a dark page with one neon accent
- Cream background with a high-contrast serif and a terracotta accent
- Rows of identical rounded cards with the same soft shadow
- A small all-caps label above every heading, or numbered markers on content that is not a sequence
- Copy that would fit any product: "seamless", "unlock", "elevate"

Any of these can be right when the brief asks for it. They are wrong as the unexamined choice.

## 3. Explore cheaply, then commit

Sketch two or three arrangements that differ in structure, not in colour. Use grey blocks or silhouettes. Choose one with a stated reason and only then add detail. Restyling one layout three times is not exploration.

## 4. Compose

- **Focus:** one element clearly dominates by size, contrast or isolation. If two compete, demote one.
- **Grouping:** space inside a group is visibly smaller than space between groups.
- **Alignment:** choose few edges and hold them. Correct optically where round or pointed shapes look misaligned.
- **Scale:** use bold jumps. A pickup time at 112 px beside 16 px details reads instantly.
- **Empty space:** it should direct attention. An area that is only left over needs a better layout or less canvas.
- **Copy:** use real, specific text. Placeholder text hides layout problems.

## 5. Review the render, not the plan

Look at an actual image and answer each question in writing:

1. **Squint:** what do I see first? Is it the thing from line 1?
2. **Misreading:** what else could this shape be? In the same test, a banded sun above a cup looked like a burger bun. A smaller, simpler half circle fixed it.
3. **Swap:** replace the product name with a competitor's. If nothing feels wrong, the design is still generic.
4. **Missing content:** does the user have everything needed to act? An order summary without a total is unfinished, however good it looks.
5. **Edges:** zoom in on joins, overlaps and stroke ends. Defects hide there at normal size.
6. **Remove one:** delete the weakest decorative element. Keep the deletion if nothing is lost.
7. **Real size:** view it at the smallest and largest intended size, on each supported background.

Fix the largest problem, render again, and repeat. Two rounds is a sensible minimum for new work. State what changed between rounds. This is expert judgement, not user testing: do not report it as validated usability.

## Starting values

Use these only when the project has no tokens of its own.

| Item | Start with |
|---|---|
| Spacing | 4 or 8 px steps: 4, 8, 12, 16, 24, 32, 48, 64 |
| Body text on screen | 16 px, line height 1.5 to 1.7, about 45 to 75 characters per line |
| Headings | Line height 1.1 to 1.3 |
| Contrast | 4.5:1 for text, 3:1 for large text and interface parts |
| Touch targets | 44 × 44 px |

## Sources

Ideas were restated in our own words; no text or code was copied.

- Anthropic `frontend-design` skill: grounding in the subject and naming common generated-design defaults
- [visual-design-foundations](https://github.com/wshobson/agents) by wshobson: type, spacing and line-height ranges
- [Practical Typography](https://practicaltypography.com/summary-of-key-rules.html) by Matthew Butterick: line length of 45 to 90 characters (read through search results; the site timed out)
- WCAG 2.2: contrast ratios
- Our own renders on 2026-12-22 for the audit score, burger bun and missing total examples
