# FigCraft MCP production

Use this when designing screens, components, boards or diagrams with the `figcraft` MCP server. It covers judgement, traps and checks. Discover commands live with `list_commands`.

Observed on FigCraft 0.21.0, headless, on 2026-12-22. Lines marked **[docs]** come from the server's descriptions and were not executed.

## Before the first layer

1. **Context-Refresh & Initial Design Interview:** If you crossed a phase boundary (e.g., backend/MCP -> FigCraft) or experienced context compaction, re-open this file, `DESIGN.md`, and `tokens.css` before touching layers. If the project has no approved `DESIGN.md`/tokens yet, run the **First-Initial Design Interview** (`ask_question`: palette/Color Hunt, font & `H1`–`Caption` scale, multi-select web inspiration galleries, custom components/theme) before creating variables or frames. Then apply [Visual direction and taste](visual-direction-and-taste.md) (5-line direction brief plus 2–3 structural layout explorations) and [Visual refinement review](visual-refinement-review.md) (9-pass anti-slop redline when refining existing screens).
2. Open the full anti-slop & craft stack before drawing:
   - `antislop/SKILL.md`, `antislop-ui/SKILL.md` (plus its matching pattern reference such as `references/DASHBOARD-PATTERNS.md` or `LANDING-PATTERNS.md`, and `references/DESIGN-INSPIRATION-SOURCES.md`), `antislop-layoutmobile/SKILL.md`, `antislop-human/SKILL.md`, and `antislop-copywriting/SKILL.md`.
   - Relevant vendored `T1_AUDITED_MARKDOWN` craft packs (read-only playbooks; ignore any upstream CLI/script/hook mentions):
     - `external-upstreams/figma-design-system-handoff/FIGCRAFT.md`, `STATES.md`, and `MEASUREMENTS_CHECKLIST.md` (variables, modes, component sets, state tokens, handoff parity)
     - `external-upstreams/impeccable/craft-floor.md`, `critique-rubric.md`, `polish.md`, and `mode-operate.md` (or matching mode)
     - `external-upstreams/ui-ux-pro-max/references/pro-rules.md` and `quick-reference.md`
     - Existing `external-upstreams/designer-skills/` modules (`design-systems`, `interaction-design`, `prototyping-testing`, `visual-critique`) and `references/ux-flow-routing.md`.
3. Consult live web design, palette & component inspiration matching the screen type via real `search_web` / browser lookup (`colorhunt.co`, `21st.dev`, `ui.shadcn.com/examples`, `mobbin.com`, `header.design`, `recent.design`, `landdding.com`, `jiro.build`, `fontinlogo.com`, `fontshare.com`, or broader galleries in `shadow-monarch/reference/UI_UX_Design_Knowledge_Base_v2_Art_Direction_Web_Mobile_ID.md` §24). Extract curated palette hexes (WCAG AA checked via `contrast-check.py`) and 2–3 structural/interaction patterns rebuilt strictly with the project's semantic tokens (never clone pixels, copy, or brand), and state in one line which URLs were consulted (or note explicitly if offline/blocked — never fabricate).
   - **Offline Fallback (no web access / blocked galleries):** Because CSV palette/font catalogs are intentionally stripped from the `T1` vendored `ui-ux-pro-max` pack, fall back to `external-upstreams/ui-ux-pro-max/references/pro-rules.md`, `external-upstreams/ui-ux-pro-max/references/quick-reference.md`, and `shadow-monarch/reference/UI_UX_Design_Knowledge_Base_v2_Art_Direction_Web_Mobile_ID.md`, explicitly state `"offline fallback"` in your direction note, and never fabricate consulted URLs.
4. Call `inspect_document`. If the file is not yours, work on a new page or in a new file. Decide the frame sizes that matter (`390` mobile and `1440` desktop) and use real content.

## 4 Audience-Ready Baseline Gates (Complete Design Standard)

When FigCraft serves as the product's baseline design reviewed by stakeholders or audiences, do not stop at static happy-path list/board screens:

1. **Token & Component-First Gate:** Before drawing screens, define semantic variables (`variable.createCollection`, `variable.create` with Light & Dark modes) and reusable component sets (`component.createSet` / `component.combineVariants` with `default`, `hover`, `focus`, `disabled`, `error` variants) on Page `00`. Bind fills/strokes/radii via `variable.bind` instead of scattering ad-hoc hex values across screens.
2. **Audience-Complete Screen Matrix Gate:** Cover the entire interactive journey:
   - Entry / Auth / Project Switcher & Create Project modal
   - Every primary workspace screen (`1440px` desktop **and** `390px` mobile reflow)
   - **Click Detail Drawer / Modal** for every clickable entity (e.g., Kanban Task Detail with Markdown description, Gherkin AC/DoR, DoD checklist, Receipt, and MCP Capsule; API contract request/response inspector)
   - **Create / Edit Form Modals** for every mutation flow + **Destructive Confirm** (e.g., revoke API key, remove member, close sprint)
   - **Role / Permission States** (e.g., `VIEWER` read-only, last-owner protection) + `Empty`, `Loading`, `Error`, and `409 Conflict / Drift` states (plus one-time secret display where applicable).
3. **Clickable Prototype Gate (`proto.*`):** Wire real interactions on a connected flow canvas using `proto.flow.add` and `proto.interaction.add` (`onClick` -> `navigate`, `openOverlay` for modals/drawers, `closeOverlay` + Escape, `back`). Verify via `inspect_document` (`flows > 0`, zero dead nav links). When sharing with non-FigCraft audiences, export a standalone clickable bundle via `file.exportPrototypeHtml`.
4. **Backend-to-FigCraft Field Parity Check:** Compare backend schema/API structs against the drawn screens and list every persisted field (`descriptionMd`, `acceptanceCriteriaMd`, `verificationSummary`, `retroSummaryMd`, etc.). Confirm each field has a visible read/edit surface in FigCraft and the UI spec, or record an explicit `DEFERRED` note.

## Workflow

1. Set the file's system early: `variable.createCollection` / `variable.create` (Light & Dark modes), `style.create` for repeated text/paint/effect styles, and `component.createSet` for repeated controls (see `FIGCRAFT.md` and `STATES.md`).
2. Build with auto layout from the outside in: screen, regions, groups, items. Remember FigCraft creates frames with a `#FFFFFF` default fill — explicitly set `fill: "none"` on transparent layout wrapper frames! Use free positioning only for spatial canvases (ERD/charts/expressive art).
3. Send related layers in one `batch` and name steps with `as`, so later steps can use `$ref`.
4. Name every frame for its purpose.
5. Take a `screenshot` after each region. Judge the picture with section 5 of the taste guide and `impeccable/critique-rubric.md`.
6. Run `design.audit`, handle its findings, then take another screenshot (minimum 2 polish rounds).
7. Wire clickable prototype flows (`proto.flow.add` + `proto.interaction.add`) and verify with `inspect_document` (`flows`, `interactions`).

## Traps

| Trap | What happens | Do instead |
|---|---|---|
| Trusting the audit score | A generic gradient card scored 88, then 98 after `design.fix` | Use the audit for mechanical errors only. Taste comes from reviewing the screenshot |
| Default `#FFFFFF` frame fill | Transparent wrapper frames draw white strips on tinted/amber cards | Explicitly pass `fill: "none"` on every layout-only wrapper frame |
| Audit coverage | It passed "Unlock seamless productivity", a 30 px tall button and a left-aligned button label | Check copy, touch size and label alignment yourself |
| Font style missing | Inter had no `Medium` here and drew in Regular, reported only in `warnings` | Read `warnings` on every text layer. Choose a style that exists |
| Button labels | Text in an auto-layout frame starts at the left | Set `mainAlign: "center"` and `crossAlign: "center"` |
| Scope of `type.sizes` | The count covers the whole page, so unrelated screens add up | Audit one screen with `ids` |
| Static-only boards | Clickable cards have no Detail Drawer, forms, or prototype wires | Follow the 4 Audience-Ready Baseline Gates above (`proto.*` + `file.exportPrototypeHtml`) |
| Orphan backend fields | Fields like `descriptionMd` exist in DB/API but never appear in FigCraft or React UI | Run the Backend-to-FigCraft Field Parity Check before sign-off |
| Default zero-state | Only the ideal screen gets drawn | Draw empty, loading, error, conflict/drift, RBAC and long-text versions |

## Verify before delivery

- [ ] Screenshot reviewed with the seven questions in the taste guide + `impeccable/critique-rubric.md`, at least two rounds
- [ ] `design.audit` has no high findings; each remaining finding has a reason
- [ ] `python "<skills>/shadow-design/scripts/figcraft_baseline_check.py" "<file.figcraft>"` passes (add `--prototype-html "<bundle.html>"` when exporting a standalone preview)
- [ ] Token & Component-First Gate met (`variables` Light/Dark + Page `00` component sets bound, or noted why not)
- [ ] Audience-Complete Screen Matrix met (Entry/Auth, Detail Drawer/Modal, Create/Edit/Confirm Modals, Mobile `390px`, Empty/Loading/Error/Conflict/RBAC)
- [ ] Clickable prototype wired (`proto.flow.add` + `proto.interaction.add`, `inspect_document` confirms `flows > 0`, zero dead links; optional `file.exportPrototypeHtml` exported when requested)
- [ ] Backend-to-FigCraft Field Parity checked (zero silently missing schema/API fields)
- [ ] Contrast, 44 px touch targets and long Indonesian labels checked
- [ ] No default layer names, missing fonts, clipped text or detached copies of components
- [ ] Numbers and names are real or clearly marked as samples

## Hand off

For code, continue with Shadow Frontend and pass: file path, frame ids, tokens, component list, states and unresolved findings. The design file does not prove keyboard, focus or responsive behaviour; those are tested in the built interface.
