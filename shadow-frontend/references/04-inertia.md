# Inertia.js (Laravel with React, Vue or Svelte)

Names below were read from the official source repositories on 2026-12-08 ([`useForm.ts`](https://github.com/inertiajs/inertia/blob/master/packages/react/src/useForm.ts), [core `types.ts`](https://github.com/inertiajs/inertia/blob/master/packages/core/src/types.ts), [`inertia-laravel` 3.x](https://github.com/inertiajs/inertia-laravel/tree/3.x/src)). Majors differ between client and server packages: **check the installed versions in `package.json` / `composer.lock` and the matching documentation before writing code.**

## Ownership

- The controller owns the page's data and authorization; the page component renders props. Do not add a second client-side fetch layer for data the controller can send.
- Type page props from the real controller output. Send only what the screen shows; every prop is visible in the browser.
- Layout components stay persistent; page components stay thin and compose `components/ui`.

## Forms

- Use the `useForm` helper: `data`, `setData`, `post`/`put`/`patch`/`delete`, `processing`, `errors`, `reset`, `clearErrors`, `isDirty`, `progress` (uploads).
- Disable submit while `processing`. Map `errors.<field>` to the field with `aria-describedby`.
- Validation errors arrive as the shared `errors` prop from Laravel's session. Server validation stays authoritative.
- A critical mutation still needs server-side idempotency; `processing` only stops the same tab.

## Visits and reloads

- Partial reload: `only` / `except` request a subset of props; `preserveState` and `preserveScroll` keep UI position. A filter change normally keeps filters in the URL.
- Server prop types such as `Inertia::optional()`, `Inertia::defer()`, `Inertia::always()` and `Inertia::merge()` control when a prop is computed. Confirm they exist in the installed major. A deferred prop needs a loading and a failure state.
- Shared props are defined in the Inertia middleware's `share()` method. Keep it small and free of secrets; it runs on every page.

## Verify

First load, in-app navigation, back button, a validation failure, an expired session or `403`, and a double submit.

For authenticated page props or competing mutations, follow [identity changes and mutation outcomes](08-client-identity-and-mutations.md). Preserve state only inside the same authorized scope.
