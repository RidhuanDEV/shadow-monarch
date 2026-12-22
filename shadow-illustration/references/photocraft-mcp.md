# PhotoCraft MCP production

Use this for photo retouching, compositing, layered raster art and image export with the `photocraft` MCP server. Discover commands with `command_list {"compact": true, "filter": "..."}`, then read one command by its exact `id`.

Observed on PhotoCraft 0.24.6, headless, on 2026-12-22: document creation, adjustment layers and clipping only. Lines marked **[docs]** come from the server's descriptions. Retouching, masking quality and export were not executed.

## Workflow

1. **Protect the source.** Open it, note size, mode, depth and profile, and never save over it. `doc_save` without a path can write back to an opened PSD or `.pcraft` file **[docs]**.
2. **Work non-destructively.** Use adjustment layers, masks and smart objects. Paint retouching on its own layer.
3. **Order the work:** crop and perspective, cleanup, mask, match tone, match colour, shadows, grain and sharpening, output size.
4. **Name layers by purpose** and group subject, background, shadows and grade.
5. **Preview at three views:** fitted, 100% on edges, and a small thumbnail.
6. **Save the layered master,** then export copies.

## Make a composite believable

Match these in order. A later step cannot hide an earlier mismatch.

| Check | Look for |
|---|---|
| Light direction and hardness | Highlights and shadows agree. Choose another photo when they do not; flipping helps only without text or recognisable asymmetry |
| Perspective and scale | Horizon and camera height agree |
| Black and white points | The subject's darkest tone is not deeper than nearby shadows |
| Colour temperature | Neutral areas share the same cast |
| Contact | A tight, dark contact shadow plus a softer cast shadow. Shadow colour is sampled from the scene, not pure black |
| Edges | No halo from the old background; softness matches the focus at that depth |
| Texture | Grain, sharpness and compression look the same everywhere |

Check values in greyscale first, then colour. Flip the view horizontally to see errors with fresh eyes.

## Traps

| Trap | What happens | Do instead |
|---|---|---|
| Adjustment reaches everything | A new adjustment layer had `clipped: false`, so it affects all layers below | Pass `clipToPrevious: true` to grade only the layer beneath |
| Two similar command families | `image.adjustments.*` edits pixels; `layer.newAdjustmentLayer.*` stays editable | Prefer the layer version |
| Batch is not a transaction | Earlier steps stay applied after a failure **[docs]** | Check `history` in `doc_inspect` before repeating |
| Low default resolution | New documents were 72 ppi | Set pixel size from the real output; for print, see [Color, print and optimization](color-print-and-optimization.md) |
| Alpha lost on export | JPEG has no transparency | Use PNG or WebP and test on light and dark |

## People and truthfulness

Keep retouching light and preserve identity, skin texture, age and body shape. Do not alter news, evidence, identity documents or product facts. Confirm rights to every source image and keep its origin in the handoff.

## Verify before delivery

- [ ] Source file unchanged; layered master saved separately
- [ ] Edges checked at 100% on light and dark backgrounds
- [ ] The composite table above passes, including greyscale values
- [ ] Output dimensions, profile, format, alpha and file size match the brief
- [ ] Export reopened and viewed, not only the preview

## Sources

- [Krita manual: layers and masks](https://docs.krita.org/en/user_manual/layers_and_masks.html): non-destructive masks, filter layers, clipping groups
- [Photoshopped, Toronto Metropolitan University](https://pressbooks.library.torontomu.ca/photoshopped/chapter/tutorial4/) (all rights reserved; ideas only): matching light, shadows and edges
- [Figma: compositing](https://www.figma.com/resource-library/compositing/): consistency of light, temperature, scale and perspective
