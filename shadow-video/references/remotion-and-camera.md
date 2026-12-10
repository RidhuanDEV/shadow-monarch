# Remotion & Continuous Cinematic Camera Rig

Use when building programmatic React/TypeScript videos in Remotion (`shadow-video` Mode 2). Always fetch current Remotion package APIs via `context7` before writing code, and verify Remotion's license terms before commercial/organizational rendering (free for individuals and teams of <=3 people; paid license required for larger organizations).

## 1. Core Remotion Invariants

- **Frame-driven determinism:** Drive all motion with `useCurrentFrame()`, `spring()`, and `interpolate()`. Never use CSS animations/transitions or unseeded `Math.random()` (use Remotion's `random(seed)`).
- **Strict monotonic input ranges:** Every `interpolate(frame, inputRange, outputRange, ...)` `inputRange` must be strictly increasing, with `extrapolateLeft: 'clamp'` and `extrapolateRight: 'clamp'` unless overshoot is explicitly intended.
- **Asset readiness:** Gate async fonts/media/WebGL initialization with `delayRender()` / `continueRender()` and `cancelRender(err)` on failure so frames never render half-loaded.
- **Tabular numerals:** Set `fontVariantNumeric: 'tabular-nums'` on counters, timers, and ticking metrics.

## 2. Continuous-World Camera Rig

Build **one connected world** (`2x–2.5x` viewport width) and move a single shared camera (`fx`, `fy`, `z`) rather than popping disconnected cards into an empty void:

```tsx
const ease = Easing.inOut(Easing.cubic);
const KEY_T = [0, 46, 62, 78, 96, 132, 174, TOTAL_FRAMES];

const fx = interpolate(frame, KEY_T, [/* focal x */], { easing: ease, extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
const fy = interpolate(frame, KEY_T, [/* focal y */], { easing: ease, extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
const z  = interpolate(frame, KEY_T, [/* zoom */],    { easing: ease, extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

<AbsoluteFill style={{ backgroundColor: BG }}>
  <div
    style={{
      position: 'absolute',
      transform: `translate(${VIEW_W / 2 - fx}px, ${VIEW_H / 2 - fy}px) scale(${z})`,
      transformOrigin: `${fx}px ${fy}px`,
    }}
  >
    {/* All world elements share one coordinate system */}
  </div>
</AbsoluteFill>
```

- **Camera choreography:** Open tight on an active detail -> hold (two adjacent keys with equal output values; input frames stay strictly increasing) while the primary action completes -> reveal surrounding system (`14–24` frame travel) -> travel to payoff -> pull back for settled end hold (two nearly identical keys at end).
- **Intake gate:** Before coding, confirm format (`16:9`, `9:16`, `4:3`, `1:1`) and background palette via [motion-art-direction.md](motion-art-direction.md); default to warm light if delegated.

## 3. Anti-Slop Visual Rules & First-Pass Rejection Gate

- **Visual ban (unless explicit brand brief requires otherwise):** Avoid generic neon glows, bloom, luminous borders, colored drop shadows, radial gradient orbs, and dark-mode glassmorphism cards floating in space.
- **Reject before delivery if any check fails:**
  1. Aspect ratio or palette unconfirmed.
  2. Disconnected generic cards without shared spatial causality.
  3. Action happens during camera travel instead of during holds.
  4. Placeholder/fake metrics or illegible text at target mobile/feed placement.
  5. Stills (`opening`, each destination, `payoff`, `end hold`) or full MP4 show crops, dead frames, or un-clamped transforms.
