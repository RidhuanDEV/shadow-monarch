# Motion design and frame-based export

Storyboard the initial state, anticipation, key action, follow-through and settled composition. Use staging, timing, spacing, easing, arcs, and purposeful secondary action. Keep the task signal readable. Avoid overstretching a mascot's proportions, using simultaneous motions that fight for focus, or looping a celebration behind repeated app interactions.

For a wave, place shoulder, elbow and wrist pivots where the arm segments meet. Check shoulder/upper-arm overlap, wrist orientation and hand silhouette throughout the arc. Inspect both extremes and an intermediate frame for gaps and abrupt flips. Avoid rotating an isolated hand when an elbow and wrist move together.

Define when motion begins, loops, pauses, stops or resets. Loop a pending state only while it remains pending. Pair reduced motion with a meaningful still and equivalent app feedback. For SVG/CSS verify transform origin and reduced-motion behavior in the actual component. Avoid motion that blocks or delays an action.

For spritesheets, agree frame size, order, origin, timing, padding and atlas metadata with the consumer. Render the atlas with the project's player and inspect boundaries for bleeding. For GIF check palette/alpha tradeoffs and timing in the target; deliver a suitable still alongside it if required.

Measure runtime performance only when execution scope allows. Capture observed timestamps and frames, and separate player observation from real device performance.

## Code-native principles and timing

| Principle | In code |
| --- | --- |
| Squash and stretch | Asymmetric scale that keeps area (`scale(1.1, 0.91)`). |
| Anticipation | A 2 to 4 frame counter-offset before the move. |
| Staging | Depth and contrast direct the eye to one subject. |
| Straight ahead and pose to pose | Simulate per frame for particles; interpolate between key states for UI and characters. |
| Follow-through and overlapping | Stagger children by 60 to 100ms. |
| Slow in, slow out | `cubic-bezier()` or a damped spring. |
| Arc | Quadratic or cubic Bezier paths, or polar motion. |
| Secondary action | A small reaction after the primary settles. |
| Timing | 24fps cinematic, 30fps broadcast, 60fps interface. |
| Exaggeration | Bounded by the personality budget. |
| Solid drawing | Consistent layering and light direction. |
| Appeal | Restraint and hold time. |

| Moment | Duration | Easing |
| --- | --- | --- |
| Text reveal | 250 to 400ms | ease-out |
| Logo assembly | 500 to 1000ms | custom deceleration |
| Transition | 200 to 350ms | ease-in-out |
| Lower third | 200 to 300ms in, 150 to 200ms out | ease-out in, ease-in out |

Overshoot of a damped spring: `exp(-zeta * pi / sqrt(1 - zeta^2))` for damping ratio `0 < zeta < 1`. About 0.8 gives 1.5%, 0.5 gives 16%. A CSS approximation with overshoot is `cubic-bezier(0.34, 1.56, 0.64, 1)`.
