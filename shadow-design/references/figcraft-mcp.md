# FigCraft MCP production

Use this when designing screens, components, boards or diagrams with the `figcraft` MCP server. It covers judgement, traps and checks. Discover commands live with `list_commands`.

Observed on FigCraft 0.21.0, headless, on 2026-12-22. Lines marked **[docs]** come from the server's descriptions and were not executed.

## Before the first layer

1. Read [Visual direction and taste](visual-direction-and-taste.md) and write its five lines. For an existing product, read its tokens and screens instead.
2. Load `antislop-ui` for its pattern lists. For a real product flow, define states first with the main Shadow Design skill.
3. Call `inspect_document`. If the file is not yours, work on a new page or in a new file.
4. Decide the frame sizes that matter, for example 390 and 1440 wide, and the real content.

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
