---
name: shadow-idds
description: "Use when the UI is for an Indonesian government agency or names IDDS, INAgov or INA Digital (@idds/react, @idds/vue)."
---

# Shadow IDDS

Build government web interfaces on the INA Digital Design System (IDDS). Source of truth: the
[official documentation](https://design.inadigital.go.id/getting-started/overview/) and the installed packages.
The notes here are a dated summary (read 2026-12-11) written in our own words; they are not the standard itself.

## Workflow

1. **Identify the agency and project.** Which instansi, which brand theme, greenfield or existing UI.
2. **Check the stack** from the manifest and lockfile: React 18+, Vue 3.4+, or something else. Laravel with Inertia
   React uses the React package. Blade without React or Vue is not covered by a documented install: say so.
3. **Install the official package** with the project's own package manager, after approval. Do not copy IDDS
   components into the project. See [setup](references/setup.md).
4. **Set the theme once**, at the application entry. Use a built-in agency theme only when it is that agency.
5. **Compose from IDDS components and patterns** ([component map](references/components.md)). Read the export names
   and props from the installed package's type files. Never guess them.
6. **Apply** [foundations](references/foundations.md) and [Indonesian writing rules](references/writing-id.md).
7. **Audit** with [the checklist](references/audit.md) and run the checker:
   ```bash
   python "<skills>/shadow-idds/scripts/idds_check.py" <project folder>
   ```

## Precedence and limits

- Inside an IDDS project, IDDS wins over generic style advice from `antislop-ui` or `shadow-design`. Their
  accessibility floor still applies where IDDS states no value.
- IDDS use is not SPBE, security or UU PDP compliance. Hand those to `shadow-grc`, `shadow-sec`, `shadow-privacy`.
- Do not bundle INAgov or agency logos; use files the client supplies. The documentation site shows no reuse
  licence, so link to it instead of copying its text. The npm packages declare MIT.
- Whether IDDS is required for a given client is a contract or regulation question: ask for the written source
  before stating it in a deliverable.

## Reference Guide

| Task | Read |
|---|---|
| Install, themes, dark mode, Laravel and Vue notes | [setup.md](references/setup.md) |
| Colour roles, type scale, spacing, icons, accessibility | [foundations.md](references/foundations.md) |
| Which component or pattern to use, and its rules | [components.md](references/components.md) |
| Microcopy, tone, error messages, capitalisation | [writing-id.md](references/writing-id.md) |
| Review before handover | [audit.md](references/audit.md) |
| Checking this skill | [evaluations.md](evaluations.md) |
