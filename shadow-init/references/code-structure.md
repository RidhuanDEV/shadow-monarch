# Code readability and structure

The source of the **Code Readability & Structure** section that `shadow-init` writes into `AGENTS.md`. Every agent and person writing code in the repository should produce the same shape, so a change made by one agent reads like a change made by another.

The repository's own formatter and linter settings win where they disagree with this file. Apply these rules to code you write or change; do not restyle untouched code (that is a separate, agreed refactor).

The preferred shape for each language is a complete, compiled example in [`../templates/snippets/`](../templates/snippets/): the same small `profile check` command in every language, so the rules can be compared side by side.

## 1. General

- **Vertical spacing.** Separate different steps (setup, guard clauses, loops, I/O, return) with one blank line. Do not separate lines that belong to one step.
- **Thin entry points.** `main()`, route handlers, controllers and CLI commands parse input, call one function per command or use case, and turn the result into output. Validation and business rules live in named helpers.
- **Nesting at most 2 to 3 levels.** Use guard clauses (early return or `continue`) or extract a helper before indentation goes deeper (`if -> for -> if -> try` is the limit).
- **Named boolean predicates.** A condition with more than two or three clauses becomes a variable or function whose name states the meaning (`canReceiveMail`, `isProfileModified`).
- **One step per line for awaited and parsed values.** Store the result of an `await` (or a fallible call) in a variable before passing it to another call such as a parser.
- **Functions do one job** and stay short (about 40 to 50 lines at most); the name states the intent.

Avoid:

```ts
async function check(url: string) {
  const data = JSON.parse(await (await fetch(url)).text());
  if (data && data.isActive && !data.isLocked && data.email && data.email.includes("@")) {
    for (const role of data.roles) { if (role === "admin") { if (!data.mfa) { return false; } } }
    return true;
  }
  return false;
}
```

Prefer: [typescript.ts](../templates/snippets/typescript.ts).

## 2. TypeScript and JavaScript

- Always use braces for `if`, `else`, `for`, `while` and `do`, even for one statement.
- Never put `await` inside `JSON.parse()`, `JSON.stringify()` or another call's arguments; bind it to a variable first.
- No nested ternaries; use a guard clause or a named variable.
- Lint support, if the team agrees to add it: ESLint `curly: ["error", "all"]`, `max-depth: ["error", 3]`, `complexity`.

## 3. Python

- One statement per line: no `if x: return y` on one line.
- Bind `await` results to a variable before parsing them (`text = await ...` then `json.loads(text)`).
- Use guard clauses with `return` or `continue` instead of nested `if` blocks.
- Lint support, if the team agrees: Ruff `E701` (statement on the same line as a colon) and `C901` (complexity).

## 4. Go

- Handle each error right after the call with `if err != nil { return ... }` and keep the happy path unindented.
- `main()` only wires dependencies and calls `run()`, which returns an exit code or error.
- Lint support, if the team agrees: golangci-lint `nestif` and `gocognit`.

## 5. Rust

- Keep `main()` to argument parsing and dispatch; return `ExitCode` or `Result` from it.
- Prefer `let ... else` and `?` to nested `match` or `if let` blocks.
- Bind `.await?` results to a variable before passing them on (`let body = response.text().await?;` then parse `body`).

## 6. PHP

- `declare(strict_types=1);` and braces on every control structure.
- Guard clauses at the top of methods; controllers delegate to Actions or Services.
- Lint support: Laravel Pint or PHP-CS-Fixer, whichever the repository already uses.

## 7. Java and Kotlin

- Braces on every `if`, `else`, `for` and `while` (Java and Kotlin), even for one statement.
- `main` delegates to a `run` method that returns an exit code; services hold the logic.
- Kotlin: prefer `?: return` guards to nested `if` blocks.
- Lint support, if the team agrees: Checkstyle `NeedBraces` and `NestedIfDepth` (Java); detekt `NestedBlockDepth` (Kotlin).

## 8. C# / .NET

- Braces on every control statement; enforce with `csharp_prefer_braces = true` in `.editorconfig` (rule `IDE0011`) if the team agrees.
- Store `await` results in variables before deserializing them; pass `CancellationToken` through.
- Pattern matching (`args is ["check", var path]`) for argument dispatch instead of nested `if` blocks.

## 9. Dart and Flutter

- Braces on every control flow statement (lint `curly_braces_in_flow_control_structures`).
- Bind `await` results before decoding them.
- Flutter: extract a widget when `build()` nests deeper than three layout levels or mixes several concerns.

## 10. Frameworks

- **React:** in a component, hooks first, then derived values, then event handlers, then the returned JSX. No nested ternaries in JSX; return early for loading and error states.
- **Next.js:** pages and layouts fetch and compose; logic sits in server-only modules.
- **NestJS and Express:** controllers and route handlers only validate, call one service method and map the result.
- **FastAPI and Django:** handlers and views only parse, call a service and return; no business rules or queries in them.
- **Laravel:** one action per controller method, a few lines long, delegating to an Action or Service.
- **Axum:** handlers only extract, call a service and map the error type.
