# Local Frame-Accurate Video Deconstruction & Visual Matching

Use when analyzing or rebuilding an existing reference clip locally with `ffmpeg`, `ffprobe`, Playwright, and HTML/SVG/Canvas.
**Policy:** Run 100% locally. Never upload user footage to third-party re-shoot clouds, never invoke external usage telemetry beacons, and never spawn detached background processes without explicit ownership/teardown.

## 1. Exact Timing & Geometry Probing

1. **Probe stream metadata first:**
   ```powershell
   ffprobe -v error -show_entries stream=width,height,r_frame_rate,nb_frames,duration -of json input.mp4
   ```
   - Preserve fractional frame rates (`30000/1001`) and compute composition duration from `nb_frames / fps` (not audio length).
   - Express every event timestamp as `floor(frame_index / fps)` to 6 decimals (e.g., frame 83 at 30fps = `2.766666s`; rounding up to `2.767s` lands 1 frame late).
2. **Extract dense frame strips around cuts & transitions:**
   - Coarse 1s sheets miss 1–3 frame flashes, jump cuts, and dissolves. Extract consecutive PNGs around every cut/entrance/exit (`ffmpeg -ss <start> -to <end> -i input.mp4 -vsync 0 frame_%04d.png`) and inspect pixel diffs.
3. **Caption switching:** Measure exact switch frames from caption-band pixel diffs rather than speech-to-text timestamps (captions often lead or trail audio by 1–3 frames).

## 2. Visual Matching Recipes (HTML / CSS / SVG)

- **Ink-box font sizing:** Crop a word from the source frame and from your rendered still; match the **ink bounding box** height, width, `letter-spacing`, and weight rather than guessing CSS `font-size`.
- **Sweeping fill across text:** Stack two copies of the word; animate `clip-path: inset(0 100% 0 0)` to `inset(0 0 0 0)` on the top lit copy.
- **Gradient text:** `background: linear-gradient(...)` with `background-clip: text` and transparent text fill.
- **Refractive glass text over footage:** Place a second copy of the background layer inside an SVG `<clipPath>` containing `<text>`, distort via `<feTurbulence>` (fixed `seed`) -> `<feDisplacementMap scale="40">`, plus a `15–35%` dark multiply layer and `2–3px` stroke.
- **Directional motion blur:** CSS `blur()` is symmetric and looks wrong on fast linear moves. Wrap moving elements in an SVG `<filter>` using `<feGaussianBlur stdDeviation="24 0">` (horizontal) or `"0 24"` (vertical) driven by instantaneous velocity.
- **Ghost trails & film grain:** 2–4 trailing clones at `0.5`, `0.3`, `0.15` opacity along the velocity vector; use `<feTurbulence>` with a deterministic per-frame seed for grain (note: grain lowers pixel SSIM even when visually faithful—judge by contact sheet).

## 3. Local Frame-Diff Verification

Compare rendered frames against source timestamps side-by-side (`ffmpeg` `hstack` or `3x3` contact sheet) and verify cut alignment, duration, audio sync (`loudnorm`), and `yuv420p` stream compliance before handoff.
