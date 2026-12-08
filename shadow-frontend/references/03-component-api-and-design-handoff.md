# Component API standard and design-to-code handoff

## Handoff before code

Write this table for the screen first. A row without a state or a token source is an open question, not a default.

| Component (reuse / new) | Typed props | States | Tokens | Data and events |
| :--- | :--- | :--- | :--- | :--- |
| `CatalogFilters` (new) | `value: CatalogQuery`, `onChange` | idle, loading options, empty, error | spacing, surface, focus ring | writes URL query |

Take states from `/shadow-design`, field names from the verified server contract.

## Component API

- **One job.** A component renders or coordinates. Fetching and business rules live in hooks or services.
- **Typed props, no boolean soup.** Prefer `variant: "primary" | "danger"` over `isPrimary` plus `isDanger`. Model exclusive states as a union.
- **Controlled or uncontrolled, documented.** Offer `value` + `onChange` for controlled use and `defaultValue` for uncontrolled; never switch between them at run time.
- **Composition over configuration.** For structured widgets expose parts (`Card`, `Card.Title`, `Card.Actions`) or `children`, not a growing list of `showX` props.
- **Escape hatches.** Forward `ref`, spread remaining native attributes, accept `className` for layout only.
- **Events carry values**, not DOM events, when the caller needs a value (`onValueChange(id)`).
- **Text comes from the caller** or the i18n layer, never hardcoded inside a primitive.

## Review questions

Can it be used twice on one screen without clashing ids? Does it survive a long label and an empty list? Is a disabled or loading state reachable? Does a keyboard user get the same actions?
