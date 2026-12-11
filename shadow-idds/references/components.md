# Components and patterns

Guides live at `https://design.inadigital.go.id/components/<slug>/guide/` and `/pattern/<slug>/guide/`. Read the
guide for any component not summarised below. Export names and props come from the installed package.

**Components (26):** accordion, alert, avatar, badge, breadcrumb, button, button-group, card-content, chart,
checkbox, chip, date-picker, drawer, dropdown, file-upload, loading, modal, pagination, radio-button, stepper,
tab-menu, table-cell, text-input, toast, toggle, tooltip.

**Patterns (15):** 404 section, blog-post, blog-section, card-data, dashboard, empty-state, faq, footer, header,
login-register, navbar, otp, searchbar, sidebar, table.

## Rules read from the guides (2026-12-11)

| Item | Rules |
|---|---|
| Button | One primary per screen and per dialog. Short verb labels. Sizes 56, 48, 44, 40, 32px. A link-style button only navigates. |
| Text input | Text Field for short values, Text Area for sentences. States: default, hover, focus, warning, error, success, disabled. |
| Dropdown | Short labels, few items, scroll when long, same width as its field. |
| Modal | Blocking. Alert has one required action; Confirm has two, for destructive steps; Task can always be closed. About three lines for messages, vertical scroll only. |
| Confirmation | The modal guide shows `ConfirmationProvider` and `useConfirmation()` from the package; `confirm()` resolves true or false. Use it instead of `window.confirm`. |
| Table | Entity name first, status and actions last. Left-align text, right-align numbers and money. Paginate large sets, 30 rows by default. |
| Login and register | Label every field, "Lupa kata sandi" under the password, specific error messages, captcha only when needed, buttons "Masuk" or "Daftar". |
| Header | Three to five main items. Logo and action must have enough contrast. |
| Footer | Consistent columns, accordion on mobile, no primary action button. |

## Checked against `@idds/react` 1.6.73 (2026-12-11)

A login page with `setBrandTheme('panrb')` passed typecheck and build. Names that differ from other libraries:
`Button hierarchy=` (not `variant`), `prefixIcon`/`suffixIcon`, `TextField`, `TextArea` and `PasswordInput`
`onChange` receives the **string**, `Alert variant="info|success|caution|critical|neutral"`.

**Accessibility defect seen in server-rendered markup.** `TextField` and `PasswordInput` build `id` from the label,
so `label="Kata sandi"` gives `id="kata sandi"`; `aria-describedby="kata sandi-status"` then points at two ids that
do not exist and the error message is not announced. `aria-invalid` is not set either. Always pass both:

```tsx
<PasswordInput id="kata-sandi" aria-invalid={error ? true : undefined} label="Kata sandi"
  status={error ? 'error' : 'neutral'} statusMessage={error} value={value} onChange={setValue} />
```

Recheck after upgrading, and test with the keyboard and a screen reader.

For anything IDDS has no component for, build it with the project's headless primitive and IDDS tokens, and note
the gap in the handover.
