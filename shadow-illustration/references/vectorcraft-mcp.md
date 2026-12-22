# VectorCraft MCP production

Use this when the `vectorcraft` MCP server is connected and the deliverable is editable vector art. It covers when to choose the tool, the traps that its own help does not flag, and the checks before delivery. It does not list commands: discover those live with `command_list`.

Behaviour below was observed on VectorCraft 0.27.0, headless, on 2026-12-22. Lines marked **[docs]** come from the server's tool descriptions and were not executed. Recheck after an upgrade.

## Choose the tool

| Situation | Use |
|---|---|
| Boolean shapes, multi-artboard sets, text converted to outlines, PDF/EPS/AI export, tracing a flat logo | VectorCraft |
| One simple icon or a small edit to an existing SVG | Edit the SVG by hand. It is shorter, keeps `currentColor`, and gives a clean diff |
| Many files from one template or data source | [Programmatic image pipelines](programmatic-image-pipelines.md) |
| Photo retouching, painterly texture, raster layers | [Raster production](raster-production.md) |
| UI screens, components, auto layout | Shadow Design |
| Server missing or failing | Author SVG by hand with [SVG authoring](svg-authoring-and-rendering.md) and say the MCP route was not used. Do not install or reconfigure anything unasked |

## Workflow

1. **Preflight.** Call `agent_folders` and `inspect_document`. Writes outside `write_folder` are refused. If the active document is not yours (`dirty: true`, a `path`, or existing art), leave it alone and create your own.
2. **Create a named document** with `file.new`, sized to the target (`width`, `height`, `units: "Pixels"` for screens). Coordinates are points, y down, origin at the first artboard's top-left.
3. **Decide the idea first** with [Visual direction and taste](../../shadow-design/references/visual-direction-and-taste.md). Then block in the silhouette with a few primitives, then render and review before adding detail. Apply [Vector geometry](vector-geometry.md) for anchors, joins and holes.
4. **Name every object** you will revisit or export. By default names become SVG `id` values.
5. **Group related edits** in `command_batch` with `atomic: true` and a `label`, so one undo reverts the whole idea.
6. **Save the editable master** (`.vectorcraft`) separately from the runtime export. An SVG export is not the master.
7. **Export, then inspect the exported file**, not only the preview.

Fetch help narrowly: `command_list` with `brief: true` to find an id, then the exact id as `filter` to read its parameters. Avoid an unfiltered `command_list` and `document.formats`: the latter returned about 110,000 characters.

## Traps

| Trap | What happens | Do instead |
|---|---|---|
| Paint is inherited | A shape drawn without paint takes the previous object's fill and stroke, with no warning | Pass explicit `fill` and `stroke` on every `draw_shape` and `draw_path`; use `"none"` where intended |
| Undo after a failure | A failed step adds no history entry, so `undo` removes the last *successful* edit | Read `history` in `inspect_document` before undoing |
| `ids` is not universal | `set_paint` and `transform` take `ids`; some commands reject it, such as `object.path.outlineStroke` | Run `select.set {ids}` first, then the command |
| Tiny previews | `render_preview` drew a 24 pt artboard at 24 px although `max_side` was 384 | Export PNG with `scale` (8 gives 192 px) to review small art |
| Bounds ignore strokes | Reported `bounds` follow the path geometry, so a 2 pt centred stroke extends 1 pt further on each side | Add half the stroke width when checking margins and clipping |
| Live text in SVG | Text is exported as `<text>` naming a font, with an empty `warnings` list. It changes on machines without that font | Set `outlineText: true` for logos and artwork. Keep live text only if the consumer loads the font |
| No `currentColor` | `set_paint` rejects it as a bad colour | Draw in one placeholder hex, then replace that hex in the exported SVG |
| Fixed size | SVG has `width` and `height` by default | `options: {"responsive": true}` leaves only `viewBox` |
| Id collisions | Ids such as `Layer_1` repeat across files and clash when several SVGs are inlined | `objectIds: "minimal"`; use `"unique"` **[docs]** if ids must survive |

Starting point for a web icon or logo export:

```json
{"format": "svg", "outlineText": true, "options": {"responsive": true, "objectIds": "minimal", "minify": true}}
```

Leave out `path` to get the bytes back as base64, which suits small checks. Drop `minify` when people will review the file in diffs. Do not rely on the `<title>` for accessibility: it is the document name. Set the accessible name where the SVG is used.

## Trace a flat logo

Follow the reconstruction rules in [Vector geometry](vector-geometry.md#raster-to-vector-tracing-png-or-jpg-to-svg): ask for the original vector first, treat a trace as an underlay, and compare renders.

- `Flat Logo` is the preset for flat colours. Gradients and photos are refused **[docs]**.
- A trace includes the white background as a full-size path. Remove it, or set `ignoreWhite` **[docs]**, unless white is part of the mark.
- A traced circle came back as a four-anchor path with coordinates such as `0.009`. Rebuild circles, straight edges and symmetry as real shapes when precision matters.
- Read `paths`, `anchors`, `colors` and `warnings` in the reply. More colours or anchors than the logo visibly has means noise: adjust the settings or redraw.

## Verify before delivery

- [ ] Rendered at the real target size and enlarged, on light and dark backgrounds
- [ ] Misreading check: name what else the shape could be. A test logo of a banded sun over a cup read as a burger bun
- [ ] Stroke ends and overlaps inspected at 4x or more; in the same logo a handle end poked out of the cup
- [ ] `inspect_document`: no stray, hidden or default-named objects; bounds stay inside the artboard, including stroke width
- [ ] Exported SVG: correct `viewBox`, no unexpected `<text>`, `<image>` or external link, colours match the brief
- [ ] Basic-shape SVG passes `python scripts/inspect_static_svg.py <file> --viewbox 0 0 W H`. It accepts a small subset: VectorCraft writes `stroke-miterlimit` on miter-joined strokes and the checker fails that valid attribute. Read each failure before rejecting the file
- [ ] Opened in the real consumer: browser, app or print workflow. VectorCraft's own render does not prove this
- [ ] Print: colour mode, bleed and fonts checked with [Color, print and optimization](color-print-and-optimization.md)

## Hand off

Report the master path, export paths, artboard size, fonts used and whether they were outlined, export options, and the VectorCraft version if known. Mark any skipped check as `NOT_RUN`. Close only the documents you created.

| Next step | Give it |
|---|---|
| Raster compositing in PhotoCraft | PNG at final pixel size with alpha, plus the SVG |
| Page layout in DesignCraft | PDF or SVG, with final dimensions and bleed |
| Interface design in FigCraft or code | Responsive SVG with text outlined |
| Motion in EffectCraft | SVG with one named object per moving part, so keep `objectIds` at its default |

These routes are format suggestions. The import into each app has not been tested here, so check it on the first asset.
