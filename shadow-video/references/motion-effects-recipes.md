# Motion Effects (`window.seek()`) & Reference Breakdown

Build standalone, zero-dependency, frame-exact HTML/SVG/Canvas motion graphics that export cleanly through `shadow-video` Mode 2 (Playwright + FFmpeg).

## 1. Reference-to-Motion Breakdown (Moves vs Look)

When adapting a reference video or style sample (never copy logos or third-party copy):
- **Moves reference (video/frames/contact sheet):** Extract 5 lines:
  1. `Pace`: shot hold durations in seconds.
  2. `Change`: transition mechanics between shots.
  3. `Type`: hierarchy, scale, and word arrival style.
  4. `Color & light`: contrast, ground/surface separation.
  5. `Core idea`: the single visual thread linking scenes.
- **Look reference (brand tokens/site/moodboard):** Extract hex colors (`ground`, `surface`, `ink`, `muted`, `accent`, `second_accent`), fonts, and motion personality (`Premium`, `Corporate`, `Playful`, `Energetic`).
- **Output:** Translate into a timed scene plan (exact seconds summing to target duration) ready for HTML `window.seek(seconds)` or Remotion React compositions.

## 2. Deterministic Single-Clock HTML Contract (`effect.html`)

1. **One pure time function:** Expose `window.seek(seconds)` that renders the exact DOM/Canvas state for `seconds` in any order. No `setTimeout`, no independent CSS animations, and only seeded PRNG for particles/grain.
2. **8-second seamless loop (or hold mode):**
   - `0.0s`: Start state (1 frame).
   - `0.0s -> 2.2s`: Primary transformation (eased cubic).
   - `2.2s -> 6.6s`: Hold state — keep one subtle micro-detail alive (progress bar, cursor sweep, pulse wave) so the frame never feels frozen.
   - `6.6s -> 8.0s`: Smooth return to exact start state (`seek(0)` === `seek(8)` pixel-for-pixel). In **hold mode** (under narration), stop at `6.6s` state.
3. **Render flag (`?render`):** Autoplay via `requestAnimationFrame` when opened normally, but disable autoplay when `location.search.includes('render')` so Playwright drives `window.seek(frame / fps)` deterministically.
4. **Offline & font-safe:** Inline images/SVGs and await `document.fonts.ready` before the first `seek(0)` so Frame 0 never flashes a fallback font. Label any sample numbers visibly (`illustrative`).

## 3. Sixteen Proven Motion Recipes

| Group | # & Recipe | Core Visual Mechanism |
|---|---|---|
| **Interfaces** | `01 Button -> player` | Pill button stretches into player shell; ghost outline stays at origin; play icon travels & morphs to pause. |
| | `02 Search -> results` | Search pill widens first, types query character-by-character, then 3 metric cards stagger up `14px`. |
| | `03 Card -> workspace` | Collapsed card grows from its corner along dashed guides; title moves as a shared element; contents wait past 50% scale. |
| | `04 Tabs -> panels` | Active pill stretches (leading edge before trailing edge) across tabs while label colors interpolate by overlap. |
| **Data** | `05 Chart morph` | 6 bars slim sequentially to hairlines, then a drawn line + area fill + accent end-tag emerge through the exact same 6 values. |
| | `06 Dashboard zoom` | Accent corner brackets snap onto one KPI tile; background dims; tile scales forward along dashed corner guides. |
| | `07 Spring stack` | 3 stacked cards fan out with decreasing damping (top card overshoots slightly and settles); dashed resting ghost + corner curve inset. |
| | `08 Magnetic dock` | 7 icons scale smoothly by Gaussian distance from cursor while the dock re-centers around the cursor. |
| **Type** | `09 Masked type` | Outlined headline fills vertically with artwork clipped to letterforms, tracked by an accent edge handle; subhead wipes from cut line. |
| | `10 Elastic type` | Letters stretch from center outward on a locked baseline (`wdth` readout counts down); only center letter carries accent color. |
| | `11 Text -> layout` | Single headline splits into two halves that travel and grow into a full editorial article card in reading order. |
| | `12 Image reveal` | 7 vertical shutter slats with faint edge highlights narrow sequentially left-to-right to reveal the image. |
| **Systems** | `13 Perspective shift` | 3 stacked UI layers separate in depth toward a single gently breathing vanishing point on the right. |
| | `14 Glass focus` | Blurred 5-row report; a glass lens with subtle chromatic edge slides row-by-row, sharpening and magnifying (`1.1x`) only the active row. |
| | `15 Flowing paths` | Pulses travel left-to-right from 1 source through 3 channels into 1 output node; each node answers with an expanding ring on arrival. |
| | `16 Particle logo` | Seeded scattered dots fly along gentle arcs with short trails to assemble onto a crisp grid-aligned mark. |

## 4. Local Export & Verification (`shadow-video` Mode 2)

1. Verify key frames via Playwright at `0, 1.0, 2.2, 4.4, 6.6, 7.9, 8.0` seconds (`seek(0)` == `seek(8)`, no text clipping).
2. Capture `240` frames (`30 fps * 8s`) using `?render` and pipe to FFmpeg:
   - MP4: `ffmpeg -y -framerate 30 -i frame_%04d.png -c:v libx264 -pix_fmt yuv420p -preset medium -crf 20 -movflags +faststart effect.mp4`
   - Looping GIF: `ffmpeg -y -i effect.mp4 -vf "fps=15,scale=720:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse=dither=bayer" effect.gif`
3. Inspect with `ffprobe` (`yuv420p`) and a `3x3` `qa_contact_sheet.png`.
