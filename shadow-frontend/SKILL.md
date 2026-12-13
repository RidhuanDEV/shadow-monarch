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

Feature code uses the project's UI components. It does not render raw `<button>`, `<input>`, `<select>`, `<textarea>`, `<dialog>`, or call `alert()`, `confirm()` or `prompt()`. Native elements and semantics live inside `components/ui`, on a headless primitive where behavior is complex. Never rebuild a control from `div`.

Recorded exceptions: the file picker (`<input type="file">`) and video player controls (`<video controls>`). Anything else needs a `ui-native-ok: <reason>` comment that a reviewer accepts.

## Verification

```powershell
python shadow-frontend/scripts/ui_primitive_check.py <project>/src
```

Exit `0` means clean, `1` lists violations, `2` means nothing was scanned. Run it from the skills folder, or pass the script's full path from a project. A pass says only that no raw control appears outside the primitive folder; it says nothing about visual quality or behavior.
