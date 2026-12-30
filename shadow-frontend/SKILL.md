---
name: shadow-frontend
description: "Use when coding React, Vue or Inertia components: dropdowns, date pickers, modals, comboboxes, typed props. Not for UX flows (/shadow-design) or CSS polish (/antislop-ui)."
---

# Shadow Frontend (`/shadow-frontend`) — UI Implementation & Component Contract

Use this skill whenever product UI code is written or changed: a new screen, a component, a form, or the code that follows a UI/UX fix.

- **Owner:** the `components/ui` primitive layer, feature components, typed props and client state, and the code that realises a design.
- **Boundaries:** user flows, wireframes and tokens (`shadow-design`), visual polish (`antislop-ui`), WCAG audits (`shadow-accessibility`), browser evidence (`shadow-browser`), native mobile apps (`shadow-mobile`).

## Always load with this skill

1. [FRONTEND.md](../shadow-monarch/reference/FRONTEND.md): architecture, state, rendering, async states, validation.
2. [sub-FRONTEND-MOBILE-STACKS.md](../shadow-monarch/reference/sub-FRONTEND-MOBILE-STACKS.md) §3 (Tailwind, shadcn/Radix, variants) and the section for the repo's framework.
3. The language guide of the repo, for example [lang-TYPESCRIPT-NODE.md](../shadow-monarch/reference/lang-TYPESCRIPT-NODE.md).

## Reference Guide

| Module | Topic | Load When |
| :--- | :--- | :--- |
| [01-component-contract-and-exceptions.md](references/01-component-contract-and-exceptions.md) | No raw native controls in product UI, the two recorded exceptions, the checker | Writing or reviewing any interactive control |
| [02-headless-primitive-layer.md](references/02-headless-primitive-layer.md) | Building `components/ui` on headless primitives per framework | A needed primitive is missing or still raw |
| [03-component-api-and-design-handoff.md](references/03-component-api-and-design-handoff.md) | Props, variants, composition, the design-to-code table | Turning a design into components |
| [04-inertia.md](references/04-inertia.md) | Page props, `useForm`, partial reloads, shared and deferred data | The repo uses Inertia |
| [05-video-player.md](references/05-video-player.md) | Native controls, HLS, captions, playback states | Building or changing playback |
| [06-ui-quality-gates.md](references/06-ui-quality-gates.md) | Component workshop, visual regression, budgets | Setting or reporting UI gates |
| [07-asset-sources-and-licenses.md](references/07-asset-sources-and-licenses.md) | Icons, photos, fonts, posters and the license record | Adding any third-party asset |
| [08-client-identity-and-mutations.md](references/08-client-identity-and-mutations.md) | Scoped query keys, session changes, optimistic conflicts and unknown outcomes | Session data, tenant changes or critical writes |
| [Vercel React best practices](references/external-upstreams/vercel-react-best-practices/SKILL.md) (borrowed, MIT), [upstream notes](references/external-upstreams/vercel-react-best-practices/README.md) | Waterfalls, bundle size, re-renders, server rendering | Reviewing or tuning React or Next.js performance |
| [Vercel composition patterns](references/external-upstreams/vercel-composition-patterns/SKILL.md) (borrowed, MIT), [upstream notes](references/external-upstreams/vercel-composition-patterns/README.md) | Compound components, avoiding boolean props | A component API is growing flags |
| [evaluations.md](evaluations.md) | Graded scenarios (`FE-EVAL-01..04`) | Auditing this skill's behavior |

**Borrowed packs: our rules win.** Their examples may use raw controls; the component contract below still applies. Server-component and Next.js rules do not apply to an Inertia or Vite app unless the repo uses them. A performance rule is a hypothesis until measured.

## Delivery chain (do not stop halfway)

`design → frontend → accessibility → browser`

1. **Design:** a UI/UX change starts from `/shadow-design` (flow, states, tokens). If the design already exists, read it. Then continue here; a design note alone is not a fix.
2. **Frontend (this skill):** inventory `components/ui` and tokens, reuse before creating, add the missing primitive once, then compose the feature.
3. **Accessibility:** check keyboard, focus, names and contrast with `/shadow-accessibility`.
4. **Browser:** verify the running screen with `/shadow-browser` when the task allows running a browser. Otherwise report it as `NOT_RUN`.

## Component contract (short form)

Feature code uses the project's UI components. It does not render raw `<button>`, `<input>`, `<select>`, `<textarea>`, `<dialog>`, or call `alert()`, `confirm()` or `prompt()`. Semantic base elements (`<button>`, text/checkbox `<input>`, `<textarea>`, `<dialog>`) live inside `components/ui`, on a headless primitive or custom accessible implementation. Never rebuild a control from `div`.

**Zero unthemed OS popup widgets even inside `components/ui/`:** Do NOT wrap `<select>` or `<input type="date|time|datetime-local|month|week|color">` inside `components/ui/` as a shortcut — build custom token-styled `Select` (`role="combobox"` + floating `role="listbox"`), `DatePicker`, and `ColorPicker` primitives so OS popups never clash with Light/Dark tokens. Likewise, consume semantic tokens only (`0` hardcoded `#hex`, `rgb()`, `hsl()`, `oklch()` literals outside designated token files such as `tokens.css`).

Recorded exceptions: the file picker (`<input type="file">`) and video player controls (`<video controls>`). Anything else needs a `ui-native-ok: <reason>` (or `ui-token-ok: <reason>` for color literals) comment that a reviewer accepts.

## Habits to drop

Each row is a default that looks reasonable and fails. The last column opens the module with the evidence and the code.

| Default habit | Do this instead | Open |
| :--- | :--- | :--- |
| A raw `<button>` or `<input>` in feature code | Use `Button` or `IconButton`, and `TextField`, `NumberField` or `Textarea`; native elements belong inside the primitive folder | [01](references/01-component-contract-and-exceptions.md) |
| A raw `<select>` or `<dialog>`, or `alert()`, `confirm()` and `prompt()` | Use `Select` or `Combobox`, `Dialog` or `Drawer`, and `Toast`, `ConfirmDialog` or a form in a `Dialog` | [01](references/01-component-contract-and-exceptions.md) |
| A clickable `div` in place of a control | Keep a real element inside the primitive (a `Button` renders a real `<button>`) so keyboard, focus, form submission and screen-reader behavior stay | [01](references/01-component-contract-and-exceptions.md) |
| Replacing the file picker with a custom widget | Keep `<input type="file">`, hide it visually and trigger it from a themed button | [01](references/01-component-contract-and-exceptions.md) |
| A new native exception with no stated reason | Write the reason at the line as a `ui-native-ok:` comment that a reviewer accepts | [01](references/01-component-contract-and-exceptions.md) |
| Rewriting the whole application to remove raw controls | Report the violations first and migrate only the screens the task touches; primitives stay in `components/ui` | [01](references/01-component-contract-and-exceptions.md) |
| A second client-side fetch layer for data the Inertia controller can send | Let the controller own data and authorization, type page props from the real controller output, and send only what the screen shows; pages stay thin and compose `components/ui` | [04](references/04-inertia.md) |
| An enabled submit button while an Inertia `useForm` request runs | Disable submit while `processing`, map `errors.<field>` to the field with `aria-describedby`, and keep server validation authoritative | [04](references/04-inertia.md) |
| Treating `processing` as idempotency for a critical mutation | Add server-side idempotency, because `processing` only stops the same tab | [04](references/04-inertia.md) |
| A deferred Inertia prop with no loading or failure state | Give `Inertia::defer()` props a loading and a failure state, and confirm the prop type exists in the installed major | [04](references/04-inertia.md) |
| Boolean-soup props such as `isPrimary` plus `isDanger` | Model exclusive states as one union, for example a `variant` prop | [03](references/03-component-api-and-design-handoff.md) |
| A growing list of `showX` props | Expose parts (`Card`, `Card.Title`, `Card.Actions`) or `children` | [03](references/03-component-api-and-design-handoff.md) |
| Switching a component between controlled and uncontrolled at run time | Offer `value` + `onChange` for controlled use and `defaultValue` for uncontrolled use, and document which one | [03](references/03-component-api-and-design-handoff.md) |
| Keying cached data by a bearer token | Key it by a non-secret subject identifier, tenant, permission revision, resource and normalized query parameters, with a fresh epoch at each login, logout, permission or tenant change | [08](references/08-client-identity-and-mutations.md) |
| Publishing a response after the request was cancelled | Check the captured epoch and request identity again before publishing (see `canPublish`), because cancellation alone can race a completed response | [08](references/08-client-identity-and-mutations.md) |
| Resubmitting a write after a timeout or disconnect | Mark it `outcome_unknown`, keep the draft private in its scope, and reconcile through a status lookup or the same operation key under a verified idempotency contract | [08](references/08-client-identity-and-mutations.md) |
| Reporting a gate that was not run, or inventing a budget target | Report each gate as `PASS`, `FAIL`, `NOT_RUN` or `NOT_APPLICABLE`, and never invent a target or a score | [06](references/06-ui-quality-gates.md) |
| Using a third-party asset with no license record | Add one line per asset to `assets/LICENSES.md`: file, source URL, author, license, date retrieved, changes made | [07](references/07-asset-sources-and-licenses.md) |

## Verification

```powershell
python shadow-frontend/scripts/ui_primitive_check.py <project>/src
```

Exit `0` means clean across all three checks: (1) zero raw controls/dialogs in feature code, (2) zero unthemed OS popup widgets (`<select>`, `<input type="date|time|datetime-local|month|week|color">`) inside `components/ui/`, and (3) zero hardcoded color literals (`#hex`, `rgb()`, `hsl()`, `oklch()`) outside token files (`tokens.css`, `theme.css`, etc.; override via `--token-file`). Exit `1` lists violations; `2` means nothing was scanned. Run it from the skills folder, or pass the script's full path from a project. Always pair it with live browser screenshot inspection (`/shadow-browser`) — `jsdom` and static checks alone never prove rendered layout density, popover fit, or visual hierarchy.
