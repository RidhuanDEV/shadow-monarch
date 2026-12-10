# Motion Art Direction

Define the creative motion language before writing keyframes or animation code. Consistency across shots comes from locking one easing family, one timing scale, and one transition family—and subtracting unnecessary motion.

## 1. 7-Step Direction Workflow

1. **Brief:** Audience, single core message, platform/aspect ratio, duration, and 3 mood adjectives.
2. **Tone & Energy Cell:** Pick **one** cell from the matrix below (never mix opposing cells in one piece).
3. **Motion-Language Spec:** Lock easing, base timing unit, transition family, stagger rhythm, motion budget, and hold discipline.
4. **Motion Hierarchy (3 Layers):** Rank every element into **Hero** (Primary — boldest, slowest move, lands on beat), **Support** (Secondary — smaller, faster, yields to hero), and **Texture** (Ambient — subtle slow drift, low contrast, no hard cuts).
5. **Restraint Pass:** List what stays static. Animate only when motion carries meaning.
6. **Shot Notes:** Direct intent per shot (`PURPOSE`, `HERO`, `SUPPORT`, `TEXTURE`, `TRANSITION IN/OUT`, `BEAT`), not raw keyframes.
7. **Consistency Audit:** Verify every shot obeys the locked spec before rendering final output.

## 2. Tone & Energy Matrix and Named Presets

| | Soft (organic, eased) | Sharp (precise, snappy) |
|---|---|---|
| **Calm** | Luxury, wellness, editorial — long eases, generous holds, minimal stagger | Premium tech, fintech — clean decel, tight and deliberate |
| **Kinetic** | Playful, lifestyle — bouncy overshoot, springy, loose timing | Sports, hype, gaming — fast cuts, hard snaps, beat-synced overshoot |

| Personality | Base Duration | Signature Easing | Overshoot | Use When |
|---|---|---|---|---|
| **Premium** (`Calm + Soft`) | 350–600ms (0.6s base) | `cubic-bezier(0.4, 0, 0.2, 1)` | 0% | Luxury, editorial, refined brand films |
| **Corporate** (`Calm + Sharp`) | 200–400ms (0.4s base) | `cubic-bezier(0.22, 1, 0.36, 1)` | 0–2% | SaaS, fintech, product UI, data stories |
| **Playful** (`Kinetic + Soft`) | 150–300ms (0.4s loose) | `cubic-bezier(0.34, 1.56, 0.64, 1)` | 10–20% | Lifestyle, illustration, friendly consumer |
| **Energetic** (`Kinetic + Sharp`) | 100–250ms (0.25s base) | `cubic-bezier(0.16, 1, 0.3, 1)` | 15–30% | Launch hype, gaming, high-tempo reels |

## 3. Motion-Language Spec & Rules

- **Max 2 easing curves:** One `out` (entrances/landings, e.g. `0.22, 1, 0.36, 1`) and one `in` (exits, e.g. `0.4, 0, 1, 1`). Avoid default CSS `ease`; reserve `linear` strictly for continuous loops/marquees.
- **Timing multiples:** All durations are multiples of the base timing unit (e.g., `0.5x` micro, `1x` standard, `2x` hero).
- **Stagger & hold:** Lock one stagger delay (e.g., `60ms` or `80ms`). Enforce `>= 0.3s` stillness after each beat (`>= 0.5s` on data/numbers so viewers can read).
- **Restraint rules:**
  - Never animate the entire frame simultaneously; keep an anchor still.
  - Never stack competing transitions (no wipe + spin + fade together).
  - Never loop-animate text while the viewer is reading it.
  - Never put overshoot on serious/financial metrics.
  - Limit to **one** signature "wow" moment per piece.
