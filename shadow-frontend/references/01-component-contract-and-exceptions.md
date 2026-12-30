# Component contract and exceptions

## The rule

**No raw native control in product UI.** A user never sees an unthemed browser widget, and feature code never renders one directly.

| In feature code | Use instead |
| :--- | :--- |
| `<button>` | `Button`, `IconButton` |
| `<input>`, `<textarea>` | `TextField`, `NumberField`, `Textarea` |
| `<input type="date">`, `time`, `datetime-local` | `DatePicker`, `TimeField` |
| `<input type="checkbox">`, `radio`, `range`, `color` | `Checkbox`, `RadioGroup`, `Slider`, `ColorPicker` |
| `<select>` | `Select` or `Combobox` |
| `<dialog>` | `Dialog`, `Drawer` |
| `alert()`, `confirm()`, `prompt()` | `Toast`, `ConfirmDialog`, a form in a `Dialog` |

Names follow the repository. If it already has `components/ui/button`, use that name.

## Where native elements belong

Inside the primitive folder (`components/ui` or the repo's equivalent). A `Button` renders a real `<button>`; a `TextField` renders a styled `<input type="text|email|...">`; a `Checkbox` may pair a visually-hidden `<input type="checkbox">` with a custom token-styled indicator box; a `Dialog` may render `<dialog>` or a headless primitive. This keeps keyboard, focus, form submission and screen-reader behavior. Do not replace a control with a clickable `div`.

**Banned even inside `components/ui/`:** Unthemed browser/OS popup widgets (`<select>`, `<input type="date">`, `time`, `datetime-local`, `month`, `week`, `color`) cannot be styled consistently across Light/Dark tokens and OS themes. Implement custom accessible token-styled `Select` (`combobox` + floating `listbox`), `DatePicker` (interactive calendar popover), and `ColorPicker` primitives instead (unless explicitly justified with `ui-native-ok: <reason>`).

**Design-token color discipline:** Keep all raw color literals (`#hex`, `rgb()`, `hsl()`, `oklch()`) inside the project's token file(s) (`tokens.css`, `theme.css`, `tailwind.config.*`). Feature styles and UI primitives must consume semantic CSS/theme tokens only (or carry `ui-token-ok: <reason>`).

Semantic structure (`a`, `label`, `form`, `nav`, `main`, headings, lists, tables) stays ordinary HTML in feature code. It is not a control with a browser look.

## Recorded exceptions

1. **File picker:** `<input type="file">`. The operating system owns the file dialog. Hide the input visually and trigger it from a themed button when the default look would clash.
2. **Video player:** `<video controls>` may keep native controls while they cover keyboard use, captions and seeking. A custom player needs its own keyboard and caption work, so it is a product decision.

`<input type="hidden">` is not a control.

Any other exception is written at the line, with a reason:

```tsx
{/* ui-native-ok: third-party payment iframe requires its own native field */}
<input name="card" />
```

## Checker

`scripts/ui_primitive_check.py <dir>` scans `.tsx`, `.jsx`, `.vue`, `.svelte`, and `.css`/`.scss`/`.sass`/`.less` files (skipping tests, stories, and `node_modules`) and enforces three gates by default:

1. **Feature code:** zero raw `<button>`, `<input>`, `<select>`, `<textarea>`, `<dialog>`, `alert()`, `confirm()`, `prompt()`.
2. **Primitive folder (`components/ui`):** zero unthemed OS popup widgets (`<select>`, `<input type="date|time|datetime-local|month|week|color">`).
3. **Outside token files (`tokens.*`, `theme.*`, `palette.*`, `variables.*`, `tailwind.config.*`):** zero hardcoded `#hex`, `rgb()`, `hsl()`, `oklch()`, `oklab()` literals (`var(--...)` arguments, CSS ID selectors, URL `#fragments`, and `ui-token-ok: <reason>` are allowed).

Use `--primitives <folder>` and `--token-file <name>` (both repeatable) for custom repo layouts.

Limits: it reads source text, so it does not see elements created through `createElement`, injected HTML, Blade or plain HTML templates, or a third-party widget that renders native controls. Pair it with a live DOM assertion (`document.querySelectorAll('select').length === 0`) and real browser PNG review in `/shadow-browser`.

## Existing projects

Report the violations first. Migrate the screens the task touches; do not rewrite the whole application unasked.
