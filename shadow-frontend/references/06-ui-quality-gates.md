# UI quality gates: component workshop, visual regression, budgets

Add a gate only with the tools the repository already has, or after the user accepts a new dependency.

| Gate | What it proves | What it does not prove |
| :--- | :--- | :--- |
| Type check and lint | Props and imports are consistent | That the screen renders or looks right |
| `ui_primitive_check.py` | Zero raw controls in features, zero unthemed OS popups (`<select>`/date) in `components/ui/`, zero hardcoded colors outside token files | Visual hierarchy, spacing, or runtime behavior |
| `antislop-human/contrast-check.py` | WCAG 2.2 AA contrast (`4.5:1` text, `3:1` UI) across all Light & Dark token pairs | Layout density or broken overlays |
| `jsdom` / Vitest + `axe-core` | Component logic, ARIA structure, and accessible names | Real CSS layout, card/button heights, popover wrap, or Chromium HTML5 drag-and-drop |
| Closed-loop live browser E2E + PNG inspection (`/shadow-browser`) | Real rendered layout at `1440px`/`768px`/`390px` & Light/Dark, `nativeSelectCount === 0`, `overflowX === 0`, real drag/popover interactions, and visual polish | Long-term usability with end users |
| Component workshop (Storybook, Ladle, Histoire) | Each primitive's states can be seen in isolation | Behavior with real data |
| Visual regression (for example Playwright `toHaveScreenshot`) | Pixels did not change from an approved baseline | That the baseline was good |
| Performance budget | Bundle and Web Vitals stay inside agreed numbers | Real-user experience |

## Rules

- **Never rely on `jsdom` / unit tests alone for UI redesigns or layout work:** run a closed-loop live browser render (`Build -> Live Browser Capture -> Inspect PNG -> Fix -> Re-render`) until `0` visual or overflow defects remain.
- Stories cover default, hover or focus, disabled, loading, invalid, long text and empty.
- Screenshot baselines are produced on one pinned environment; a changed baseline is reviewed like code.
- A budget needs a measured starting value and an owner. Never invent a target or report a score that was not measured.
- Report each gate as `PASS`, `FAIL`, `NOT_RUN` or `NOT_APPLICABLE`.
