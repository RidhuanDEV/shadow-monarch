# Headless primitive layer (`components/ui`)

## Choose from what the repository has

1. Reuse the repo's primitive library and wrappers.
2. If there is none, pick one headless library for the framework and keep to it. Check the installed version and its current API with `/context7` before writing code, and treat a new package as a dependency decision (`OFFICIAL-FIRST-DEPENDENCY-POLICY.md`).

| Framework | Common headless options |
| :--- | :--- |
| React | Radix Primitives (often through shadcn/ui), React Aria Components, Base UI, Headless UI |
| Vue | Reka UI, Headless UI for Vue |
| Svelte | Bits UI, Melt UI |

Not every library ships every control. Date pickers are a common gap: React Aria Components provides one, while shadcn/ui composes a calendar with a popover. Confirm before promising a control.

## Build one primitive

- One file per primitive, themed only with the project's tokens.
- Variants are typed (`variant`, `size`); no free-form color props.
- Five states: default, hover, active, focus-visible, disabled. Add loading and invalid where the control submits or validates.
- Forward `ref` and pass through standard attributes so forms and tooltips keep working.
- Keep the library's ARIA attributes and keyboard behavior.
- Controls submit with the form: verify the value reaches the form data or the form library.

## Compose in features

Feature components import from `components/ui`, hold typed props, and own no styling of their own beyond layout. When a feature needs a new look for an existing control, add a variant to the primitive.

## Check before reporting done

Keyboard only (open, move, select, close, focus returns), a long label, an empty list, a disabled and an invalid state, and a narrow screen. State which of these were run and which were not.
