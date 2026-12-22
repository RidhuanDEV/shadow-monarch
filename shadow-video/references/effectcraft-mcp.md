# EffectCraft MCP production

Use this for title cards, logo reveals, lower thirds and motion graphics with the `effectcraft` MCP server. Screen-recorded tutorials keep the normal Shadow Video pipeline. Choose Remotion instead when the video is data-driven or must live in a code repository.

Observed on EffectCraft, headless, on 2026-12-22: composition, solid, text, position keyframes, easing and contact sheets. Final render, effects and audio were not executed. Lines marked **[docs]** come from the server's descriptions.

## Before the first keyframe

1. Write the direction with [Motion art direction](motion-art-direction.md): one message, one tone cell, one timing unit, two easing curves at most.
2. Design the still frames first. If the key frame is weak without motion, motion will not save it.
3. List what stays still. Give each shot one hero movement.
4. Fix size, frame rate, duration and delivery format.

## Workflow

1. Create the composition and name every layer.
2. Build the resting layout at its final position, then add keyframes backwards from it.
3. Set easing on purpose, then offset supporting layers slightly after the hero.
4. Check motion with `render_preview` and `times`: one contact sheet shows spacing, overlap and clipping.
5. Hold text long enough to read it twice at a normal pace.
6. Save the project, render, and watch the whole file with sound.

## Timing and easing

| Movement | Easing | In EffectCraft |
|---|---|---|
| Entering | Fast start, gentle landing | `easyEaseIn` |
| Leaving | Gentle start, fast exit, shorter than the entrance | `easyEaseOut` |
| Moving on screen | Gentle at both ends | `easyEase` |
| Constant loops only | Linear | `linear` |

The names are relative to the keyframe: `easyEaseIn` slows the approach *into* a key. That is the opposite of CSS `ease-in`. CSS `ease-out` corresponds to `easyEaseIn` here.

Interface-style motion often sits between 150 and 400 ms. Larger or expressive video moves can take 500 to 1000 ms. Make exits about 50 to 100 ms shorter than entrances. Longer distance and larger objects need more time.

## Traps

| Trap | What happens | Do instead |
|---|---|---|
| Keyframes are linear by default | Movement starts and stops mechanically | Pass `interpolation`, then fine-tune with `keys.setEase` |
| Judging from one frame | Timing errors stay invisible | Use 6 to 12 `times` across the movement |
| Entering from outside the frame | Early frames look empty and text is cut mid-move | Confirm this is intended; a short move with opacity is often calmer |
| Black behind art | The composition background was black | Add a background layer, or render with alpha deliberately |
| Each batch step has its own undo | One undo reverses only the last step **[docs]** | Use the server's `batch` tool for one undo group |

## Verify before delivery

- [ ] Contact sheet reviewed for every shot, then real-time playback from start to end
- [ ] One hero movement per shot; no competing transitions
- [ ] Text stays inside safe margins and is readable at phone size
- [ ] No more than three flashes in any one second
- [ ] A still or reduced-motion version exists when used in an interface
- [ ] File checked for codec, size, frame rate, duration and audio; sound follows [SoundCraft MCP production](soundcraft-mcp.md)

## Sources

- [Material 3 motion tokens in Flutter](https://github.com/flutter/flutter/blob/master/packages/flutter/lib/src/material/motion.dart): 50 to 1000 ms duration scale and easing curves
- [Atlassian: applying motion](https://atlassian.design/foundations/motion/applying-motion): entrance and exit asymmetry, one or two properties per transition
- WCAG 2.2: flash limit
