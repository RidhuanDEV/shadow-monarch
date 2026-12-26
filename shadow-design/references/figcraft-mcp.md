# FigCraft MCP production

Use this when designing screens, components, boards or diagrams with the `figcraft` MCP server. It covers judgement, traps and checks. Discover commands live with `list_commands`.

Observed on FigCraft 0.21.0, headless, on 2026-12-22. Lines marked **[docs]** come from the server's descriptions and were not executed.

## Before the first layer

1. Open and apply [Visual direction and taste](visual-direction-and-taste.md) (5-line direction brief plus 2–3 structural layout explorations) and [Visual refinement review](visual-refinement-review.md) (9-pass anti-slop redline when refining existing screens). For an existing product, read its tokens and screens too.
2. Open the full anti-slop craft stack before drawing: `antislop/SKILL.md`, `antislop-ui/SKILL.md` (plus its matching pattern reference such as `references/DASHBOARD-PATTERNS.md` or `references/LANDING-PATTERNS.md`, and `references/DESIGN-INSPIRATION-SOURCES.md`), `antislop-layoutmobile/SKILL.md`, `antislop-human/SKILL.md`, and `antislop-copywriting/SKILL.md`. For a real product flow, define states first with the main Shadow Design skill (`references/ux-flow-routing.md`).
3. Consult live web design & component inspiration matching the screen type (`21st.dev`, `ui.shadcn.com/examples`, `mobbin.com`, `header.design`, `recent.design`, `landdding.com`, `jiro.build`, `fontinlogo.com`, or broader galleries in `shadow-monarch/reference/UI_UX_Design_Knowledge_Base_v2_Art_Direction_Web_Mobile_ID.md` §24). Extract 2–3 structural/interaction patterns rebuilt strictly with the project's semantic tokens (never clone pixels, copy, or brand), and state in one line which URLs were consulted (or note explicitly if offline/blocked — never fabricate).
4. Call `inspect_document`. If the file is not yours, work on a new page or in a new file. Decide the frame sizes that matter (for example `390` and `1440` wide) and use real content.

## Workflow

1. Set the file's system early: `design.configure` for grid, radii and brand colours **[docs]**, and variables or styles for repeated values.
2. Build with auto layout from the outside in: screen, regions, groups, items. Use free positioning only for expressive art.
3. Send related layers in one `batch` and name steps with `as`, so later steps can use `$ref`.
4. Turn repeated interface parts into components, with states as variants **[docs]**.
5. Name every frame for its purpose.
6. Take a `screenshot` after each region. Judge the picture with section 5 of the taste guide.
7. Run `design.audit`, handle its findings, then take another screenshot.

## Traps

| Trap | What happens | Do instead |
|---|---|---|
| Trusting the audit score | A generic gradient card scored 88, then 98 after `design.fix` | Use the audit for mechanical errors only. Taste comes from reviewing the screenshot |
| Audit coverage | It passed "Unlock seamless productivity", a 30 px tall button and a left-aligned button label | Check copy, touch size and label alignment yourself |
| Font style missing | Inter had no `Medium` here and drew in Regular, reported only in `warnings` | Read `warnings` on every text layer. Choose a style that exists |
| Button labels | Text in an auto-layout frame starts at the left | Set `mainAlign: "center"` and `crossAlign: "center"` |
| Scope of `type.sizes` | The count covers the whole page, so unrelated screens add up | Audit one screen with `ids` |
| Spacer frames | An empty frame that pushes content adds a meaningless layer | Prefer `spaceBetween` or two groups |
| Default zero-state | Only the ideal screen gets drawn | Draw empty, loading, error and long-text versions for real products |

## Verify before delivery

- [ ] Screenshot reviewed with the seven questions in the taste guide, at least two rounds
- [ ] `design.audit` has no high findings; each remaining finding has a reason
- [ ] Contrast, 44 px touch targets and long Indonesian labels checked
- [ ] No default layer names, missing fonts, clipped text or detached copies of components
- [ ] Numbers and names are real or clearly marked as samples
- [ ] Required states and sizes are present, or listed as `NOT_RUN`

## Hand off

For code, continue with Shadow Frontend and pass: file path, frame ids, tokens, component list, states and unresolved findings. The design file does not prove keyboard, focus or responsive behaviour; those are tested in the built interface.
