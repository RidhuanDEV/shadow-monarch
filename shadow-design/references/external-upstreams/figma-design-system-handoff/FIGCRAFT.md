---
tags:
  - documentation
  - frontend
  - figma
---
# FigCraft target — canvas recreation (optional)

Second output target for this skill: instead of **code** (CSS/Tailwind/TS), emit a
**FigCraft document** ([github.com/storytold/figcraft](https://github.com/storytold/figcraft))
and verify it with a render diff. The extraction and parity methodology
([SKILL.md](./SKILL.md) Steps 1–2, 6) stays single-sourced; only the consumer of
the inventory changes.

Use it when the ask is “recreate this Figma frame in FigCraft”, not “wire it
into our frontend”. Paste-ready prompts: [PROMPT_PACK.md](./PROMPT_PACK.md)
Prompts 7–8.

## Adapter fields (optional)

| Field | Example | Purpose |
| --- | --- | --- |
| `target` | `code` (default) / `figcraft` | Which emitter consumes the inventory |
| `figcraftCli` | `figcraft-cli` / `/path/to/figcraft-cli` | CLI binary (a release, `cargo build --release -p figcraft-cli`, or an AppImage’s `cli` subcommand) |
| `figcraftInventoryJson` | `build/figcraft-inventory.json` | Inventory the emitter consumes (`rest-to-inventory.mjs` output or hand-built) |
| `figcraftScriptOut` | `build/figcraft.json` | Emitted run script (`figcraft-cli run`) |
| `figcraftFile` | `build/<screen>.figcraft` | Saved document; render/export source for the diff |
| `figcraftManifestPath` | `build/figcraft-manifest.json` | `figmaNodeId` → predicted layer id map |
| `figcraftGapCmd` | `node scripts/compare-figcraft-to-figma.mjs --doc … --inventory …` | Gap report after a native import |
| `figcraftOverridesScript` | `build/phase2.json` | Two-pass override script (instance text swaps etc.) |
| `figcraftRenderCmd` | `figcraft-cli export build/<screen>.figcraft -o build/renders/ --scale 2` | Render side of the Step 6 visual diff |
| `figcraftParityDoc` | `build/<SCREEN>_FC.md` | Per-screen node map (the canvas sibling of `<SCREEN>_DS.md`) |

## Pipelines

### A. REST-first (preferred — structured data, no JSX dumps)

```bash
# 1. Save the Figma REST export (GET /v1/files/:key) and its image map
#    (GET /v1/files/:key/images); localize image URLs first (ASSETS.md).
node scripts/rest-to-inventory.mjs build/figma-export.json \
  --frame <rootNodeId> --images build/images.json \
  --out build/figcraft-inventory.json

# 2. Emit and run
node scripts/emit-figcraft.mjs build/figcraft-inventory.json \
  --out build/figcraft.json --manifest build/figcraft-manifest.json
figcraft-cli run build/figcraft.json --out build/screen.figcraft

# 3. Verify (Step 6 — no parity claim without this)
figcraft-cli export build/screen.figcraft -o build/renders/ --scale 2
node scripts/compare-renders.mjs <figma-screenshots>/ build/renders/ \
  --tolerance 8 --threshold 0.5 --mask build/diffs/
```

The converter maps REST geometry (absolute → parent-relative), auto layout
(alignment/sizing/padding/gap), fills/strokes/effects, text styles, component
sets + variants, instances, image fills, reactions, and any merged variables
export. Mixed text styling (`styleOverrideTable`) and grid tracks are flagged,
not guessed.

### B. MCP inventory (no REST token)

Run Prompts 1a–1e + Prompt 2, then add the `nodes` IR (below) per block and
feed that file to `emit-figcraft.mjs`. The chunked discovery discipline —
including the truncation guard — carries over unchanged.

### C. Native import first, then gap-fill

```bash
figcraft-cli convert build/figma-export.json build/base.figcraft
figcraft-cli convert build/base.figcraft build/base.json
node scripts/compare-figcraft-to-figma.mjs \
  --doc build/base.json --inventory build/figcraft-inventory.json
```

The report lists missing layers/components/variables/styles and property gaps
(effects, fills, text, geometry — geometry checks skip HUG/FILL/text-driven axes
on purpose). Fill only what it found:

```bash
# System-level gaps into the imported document (ids continue after its next_id)
node scripts/emit-figcraft.mjs build/figcraft-inventory.json \
  --only variables,styles,components \
  --base-id <next_id from base.json> --out build/gaps.json
figcraft-cli run build/gaps.json --in build/base.figcraft --out build/base.figcraft

# Instance overrides (text swaps, visibility, component swaps) — two-pass
# (after a native import there is no manifest; after Pipeline A pass
#  --manifest build/figcraft-manifest.json so instances resolve by id)
node scripts/emit-figcraft-overrides.mjs \
  --inventory build/figcraft-inventory.json --doc build/base.json \
  --out build/phase2.json
figcraft-cli run build/phase2.json --in build/base.figcraft --out build/final.figcraft
```

Re-render and diff after every pass. `--only` accepts
`variables,styles,components,nodes,interactions`; when running with `--in`,
always pass `--base-id <the file’s next_id>` so predicted ids stay true.
For deterministic CI renders add `--no-system-fonts` to the FigCraft CLI (or
set `FIGCRAFT_NO_SYSTEM_FONTS=1`); the [ASSETS.md](./ASSETS.md) licensed-font
rule is unchanged.

### D. pen.dev / Pencil (`.pen`) files

For pen.dev sources, [`tools/pen2figcraft.py`](./tools/pen2figcraft.py) converts
a `.pen` file (JSON, 2.x) straight to a FigCraft run script — variables and
`$var` binds, auto layout, text, vectors (SVG geometry fitted to the node box),
rectangles/ellipses, groups, and absolute-positioned children:

```bash
python3 tools/pen2figcraft.py BASE.pen -o build/pen.json --collection <name>
figcraft-cli run build/pen.json --out build/pen.figcraft
# id verification (sequential ids start at 2 in a fresh `run`)
figcraft-cli run build/pen.json --out build/pen.figcraft > run.jsonl
python3 tools/pen2figcraft.py BASE.pen -o build/pen.json --check run.jsonl
```

Only files containing `path` nodes need the `svgelements` package
(`python3 -m pip install svgelements`); the tool exits with instructions when it
is missing. `--check` exits 1 when any predicted id differs; `--collection`
defaults to the document name. `--extra OTHER.pen --frames "A,B"` pulls additional top-level frames
(and their variables) from another file. The same verification applies as for
the Figma paths: render (`figcraft-cli export`) and diff; unmapped node types
are reported as warnings, never guessed.

## Inventory schema (input)

The Step 1d per-block contract plus optional system sections. All top-level
keys are optional; an inventory with no emit-able content is an error.

```jsonc
{
  "target": "figcraft",                  // optional guard
  "source": { "figmaFileKey": "…", "figmaNodeId": "…", "figmaNodeName": "…", "rootNodeId": "…" },
  "fonts": { "Figma Family": "Local Family" },   // optional family map

  "collections": [ { "name": "Foundations", "modes": ["Light", "Dark"] } ],
  "variables": [
    { "name": "color/surface", "type": "color",
      "values": { "Light": "#FFFFFF", "Dark": "#0B0F14" } },
    { "name": "color/on-accent", "type": "color", "value": "#FFFFFF",
      "alias": "color/surface" }
  ],
  "boundVariables": [ { "name": "spacing/gutter", "value": "16" } ],
  "primitives": { "colorsHex": [], "colorsRgba": [], "blur": [], "radius": [],
                  "fontSize": [], "tracking": [], "gap": [] },

  "paintStyles":  [ { "name": "Surface/Card", "fills": ["#FFFFFF"] } ],
  "textStyles":   [ { "name": "Display/Hero", "fontFamily": "Inter",
                      "fontSize": 32, "lineHeight": "120%" } ],
  "effectStyles": [ { "name": "Shadows/Card",
                      "effects": [ { "type": "dropShadow", "color": "#00000033",
                                     "offsetX": 0, "offsetY": 8, "radius": 24, "spread": 0 } ] } ],

  // Component mains. Members of one set share componentSetKey/Name.
  // children build the main's content; properties bind text/boolean props.
  "components": [
    { "nodeId": "3:1", "name": "Button", "componentSetKey": "set:button",
      "componentSetName": "Button", "variantProps": { "Style": "Primary" },
      "width": 120, "height": 48, "layout": "horizontal",
      "padding": [12, 24, 12, 24], "cornerRadius": 12,
      "properties": [ { "name": "Label", "type": "text", "layer": "3:1a", "default": "Button" } ],
      "children": [
        { "figmaNodeId": "3:1a", "name": "Label", "type": "TEXT",
          "text": { "characters": "Button", "fontFamily": "Inter", "fontSize": 14 } }
      ] }
  ],

  "nodes": [ /* see Node IR */ ],

  "interactions": [
    { "from": "4:3", "to": "4:2" },                                   // click-navigate
    { "from": "4:10", "trigger": { "type": "onHover" },               // full form
      "action": { "type": "openUrl", "url": "https://example.com" },
      "transition": { "type": "dissolve" }, "durationMs": 200, "easing": "easeOut" }
  ]
}
```

### Node IR

```jsonc
{
  "figmaNodeId": "4:10",           // required for refs, manifest, interactions
  "name": "Header",
  "type": "FRAME",                 // Figma-style or FigCraft-style (see mapping)
  "x": 0, "y": 0,                  // parent-relative; omit inside auto layout
  "width": 390, "height": 96,
  "parent": "4:2",                 // flat list: reference a figmaNodeId…
  "children": [ /* … or nest directly */ ],

  // node.set props: top-level conveniences (fills, cornerRadius, padding, gap,
  // layout, mainAlign, crossAlign, sizingH/V, effects, opacity, clip, isMask,
  // maskType, constraints, grids, text props, …) or a props object merged on top.
  "fills": ["#0B0F14"],
  "layout": "horizontal", "gap": 12, "padding": [24, 16, 24, 16],

  "bind":      { "fills/0/color": "color/surface" },   // variable.bind fields
  "styleRefs": { "text": "Display/Hero", "fill": "Surface/Card" },
  "text":      { "characters": "Welcome", "fontFamily": "Inter", "fontSize": 32,
                 "styledRuns": [ { "start": 0, "end": 4, "fontStyle": "Bold" } ] },
  "componentRef": "3:1", "variantProps": { "Style": "Primary" },
  "properties": { "Label": "Get started" },             // instance.setProperties
  "overrides":  [ { "layerId": "3:1a", "characters": "Get started" } ],  // two-pass
  "imagePath": "apps/web/public/home/art.png",          // image (localized)
  "path": "M0 0 L10 10",                                // vector
  "booleanOperation": "union",                          // boolean groups
  "operation": "union"                                  // alias
}
```

## Mapping

| Inventory | FigCraft command(s) |
| --- | --- |
| `collections` / `variables` / `boundVariables` / `primitives` | `variable.createCollection` → `variable.create` → `variable.set {alias}` |
| `paintStyles` / `textStyles` / `effectStyles` | `style.create {type: paint\|text\|effect}` |
| `components[]` (single) | `node.create` (frame) → children → `component.create` |
| `components[]` sharing a set key | … → `component.combineVariants` (+ `node.set {name}`) |
| `components[].properties` (text/boolean) | `component.addProperty {layer}` (variant props come from variant names) |
| `nodes[]` frame/rectangle/ellipse/polygon/star/line/arrow/vector/section/slice | `node.create` (+ `props` = `node.set` keys) |
| `nodes[]` text | `text.create` (+ `node.set {name}`, `text.style` for `styledRuns`) |
| `nodes[]` group | children → `object.group` → `node.set {name}` |
| `nodes[]` boolean | operands → `bool.union\|subtract\|intersect\|exclude` → `node.set` |
| `nodes[]` instance | `instance.create` → `instance.setProperties` |
| `nodes[]` image | `image.place` (`imagePath` must exist where the CLI runs) |
| `bind` | `variable.bind` per field |
| `styleRefs` | `style.apply` (`target: fill\|stroke` for paint styles) |
| `interactions[]` | `proto.interaction.add` (shorthand click-navigate or full trigger/action/transition) |
| `overrides` | two-pass: `emit-figcraft-overrides.mjs` → `node.set` / `instance.swap` by real ids |

## Id prediction and the manifest

`figcraft-cli run` assigns layer ids in order (a fresh document: page `1`, first
layer `2`). `instance.create` also allocates ids for the whole copied subtree,
which the emitter accounts for; combine it with `--manifest` and predicted ids
stay true. With `--in <file>`, pass `--base-id <the file’s next_id>` (the
converted JSON reports it). Join the manifest with the run output lines
(`{"command":…,"ok":true,"result":{"id":7},"step":26}`) to store real ids;
`figcraft-cli convert` gives the same ids for audits. A failed step rolls back
the whole script (`"rolledBack": true`), so a partially applied file never lands.

## Verification

| Check | Command |
| --- | --- |
| Runs headless | `figcraft-cli run build/figcraft.json --out build/screen.figcraft` |
| Visual parity (Step 6 gate) | `node scripts/compare-renders.mjs figma-renders/ build/renders/ --tolerance 8 --threshold 0.5 --mask build/diffs/` |
| Import/recreation gaps | `node scripts/compare-figcraft-to-figma.mjs --doc build/screen.json --inventory build/figcraft-inventory.json --fail-on-gaps` |
| Layer ids | manifest ↔ run output / converted JSON |

## Honest limits

- **Mixed text styling:** first style wins; `styleOverrideTable`/character
  overrides beyond `styledRuns` are not converted.
- **Grids:** Figma layout grids map best-effort (`grids` passthrough); verify
  tracks in FigCraft.
- **Prototypes:** triggers/actions pass through when present
  (`proto.interaction.add` schema); flows and device settings (`proto.settings`,
  `proto.flow.*`) are not emitted.
- **Instance swaps/deep overrides:** the two-pass helper finds the instance by
  `figmaNodeId` when given the phase-1 `--manifest`, otherwise by layer-name path
  paired in document order — when the inventory and document disagree on how
  many layers share a path, it warns and skips. Inside the instance, layers match
  by whole name segments; several matches warn and take the first.
- **Render diff pairing:** `compare-renders.mjs` pairs files by relative path;
  unpaired files and a run with zero pairs fail — name the FigCraft exports to
  match the Figma screenshots.
- **Masks/booleans/constraints:** carried when the inventory has them
  (`isMask`, `maskType`, `constraints`, `booleanOperation`) — Figma codegen
  drops these, so capture them in Step 1d.
- **Fonts:** licensed font binaries never come from a Figma export; use the
  project font drop and `fonts`/adapter mapping (a missing family silently
  falls back — check `text.fonts` in the FigCraft MCP/CLI when text looks off).
- **Gap report matching:** each document layer satisfies at most one expected
  layer — exact path first, then the same name elsewhere (listed as
  `matchedByNameOnly`). Layers inside instances are not reported as extra.
- **Rotation:** converted from Figma radians as a best-effort guess — verify
  rotated layers.

Anti-pattern: claiming canvas parity from a successful `figcraft-cli run`.
Parity is the render diff against the captured Figma screenshots ([SKILL.md](./SKILL.md) Step 6);
a green run only proves the commands applied.
