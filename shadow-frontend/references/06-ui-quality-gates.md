# UI quality gates: component workshop, visual regression, budgets

Add a gate only with the tools the repository already has, or after the user accepts a new dependency.

| Gate | What it proves | What it does not prove |
| :--- | :--- | :--- |
| Type check and lint | Props and imports are consistent | That the screen works |
| `ui_primitive_check.py` | No raw control in feature code | Visual or keyboard quality |
| Component workshop (Storybook, Ladle, Histoire) | Each primitive's states can be seen in isolation | Behavior with real data |
| Visual regression (for example Playwright `toHaveScreenshot`) | Pixels did not change from an approved baseline | That the baseline was good |
| Accessibility scan plus keyboard pass | Common violations and focus order | Full WCAG conformance |
| Performance budget | Bundle and Web Vitals stay inside agreed numbers | Real-user experience |

## Rules

- Stories cover default, hover or focus, disabled, loading, invalid, long text and empty.
- Screenshot baselines are produced on one pinned environment; a changed baseline is reviewed like code.
- A budget needs a measured starting value and an owner. Never invent a target or report a score that was not measured.
- Report each gate as `PASS`, `FAIL`, `NOT_RUN` or `NOT_APPLICABLE`.
