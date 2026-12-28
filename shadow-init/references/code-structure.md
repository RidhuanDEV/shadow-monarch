# Code readability and structure

The source of the **Code Readability & Structure** section that `shadow-init` writes into `AGENTS.md`. Every agent and person writing code in the repository should produce the same shape, so a change made by one agent reads like a change made by another.

The repository's own formatter and linter settings win where they disagree with this file. Apply these rules to code you write or change; do not restyle untouched code (that is a separate, agreed refactor).

The preferred shape for each language is a complete, compiled example in [`../templates/snippets/`](../templates/snippets/): the same small `profile check` command in every language (a service class with an injected repository and audit log, a thin entry point), so the rules can be compared side by side. Every line of every example fits in 80 columns.

## 1. General

- **Vertical spacing.** Separate different steps (setup, guard clauses, loops, I/O, return) with one blank line. Do not separate lines that belong to one step.
- **Thin entry points.** `main()`, route handlers, controllers and CLI commands parse input, call one function per command or use case, and turn the result into output. Validation and business rules live in named helpers.
- **Nesting at most 2 to 3 levels.** Use guard clauses (early return or `continue`) or extract a helper before indentation goes deeper (`if -> for -> if -> try` is the limit).
- **Named boolean predicates.** A condition with more than two or three clauses becomes a variable or function whose name states the meaning (`canReceiveMail`, `isProfileModified`).
- **One step per line for awaited and parsed values.** Store the result of an `await` (or a fallible call) in a variable before passing it to another call such as a parser.
- **Functions do one job** and stay short (about 40 to 50 lines at most); the name states the intent.
- **Names say what a thing is for.** Use one domain term per concept in folders, functions, tables, permissions, events and API paths, never an internal module or ticket code. Codes stay in documents and in comments that cite a requirement. After a rename, search for prefix matches and string constants too, because the compiler does not check them.

### Line width and wrapping

- **80 columns at most** (a tab counts as 4), unless the repository's formatter configures another width.
- **One item per line** when a call, constructor, object or array literal, parameter list, function signature or class declaration does not fit on one line, or has more than three arguments, properties or parameters. Put a trailing comma after the last item where the language allows it.
- **Long conditions** break before (or after, as the formatter prefers) each `&&` / `||` / `and` / `or`, one clause per line, and are named (see above).
- **Method chains** with more than two calls, or that do not fit, put one call per line.
- A function body is never written on the same line as its signature, and a class body never on the same line as its declaration.

Avoid (one line, 144 columns):

```ts
await req.tenantDb.insert(tenantAudit).values({ actor: user.id, tenantId: user.tenantId, action: 'lab.quota.request', subject: user.tenantId });
```

Prefer:

```ts
await req.tenantDb
  .insert(tenantAudit)
  .values({
    actor: user.id,
    tenantId: user.tenantId,
    action: "lab.quota.request",
    subject: user.tenantId,
  });
```

### Object-oriented design

Use the object-oriented form that is idiomatic for the language:

- **Behavior lives in classes with one responsibility**: services for use cases, repositories for data access, clients for external systems, value objects or records for data.
- **Inject collaborators through the constructor** and keep them in private, read-only fields. A class does not create its own database, HTTP client or logger.
- **Depend on interfaces** (or protocols, traits, abstract classes) for collaborators, so tests can pass a fake.
- **The entry point only wires and dispatches**: `main()`, a route or a command builds the objects (or gets them from the container) and calls one method.
- **Do not force classes where the language or framework says otherwise**: Go uses structs with methods and small interfaces defined where they are consumed; Rust uses structs, `impl` blocks and traits; React UI stays function components with hooks, while services and API clients beside it can be classes.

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
- Services are classes with collaborators passed to the constructor; declare the fields explicitly (`private readonly x: X;`) rather than with parameter properties, which `erasableSyntaxOnly` and Node type stripping reject.
- Lint support, if the team agrees to add it: Prettier `printWidth: 80`; ESLint `curly: ["error", "all"]`, `max-depth: ["error", 3]`, `complexity`, `max-len` only if Prettier is not used.

## 3. Python

- One statement per line: no `if x: return y` on one line.
- Bind `await` results to a variable before parsing them (`text = await ...` then `json.loads(text)`).
- Use guard clauses with `return` or `continue` instead of nested `if` blocks.
- Services are classes taking collaborators in `__init__`; collaborators are typed with `typing.Protocol`; data is a frozen `@dataclass`.
- Lint support, if the team agrees: Ruff or Black `line-length = 80`; Ruff `E701` (statement on the same line as a colon) and `C901` (complexity).

## 4. Go

- Handle each error right after the call with `if err != nil { return ... }` and keep the happy path unindented.
- `main()` only wires dependencies and calls `run()`, which returns an exit code or error.
- Types with behavior are structs with methods, built by a `NewX` constructor that takes interfaces; interfaces stay small and are declared by the consumer.
- gofmt does not wrap lines: wrap long calls and signatures by hand, one argument per line with a trailing comma.
- Lint support, if the team agrees: golangci-lint `lll` (line length 80), `nestif` and `gocognit`.

## 5. Rust

- Keep `main()` to argument parsing and dispatch; return `ExitCode` or `Result` from it.
- Prefer `let ... else` and `?` to nested `match` or `if let` blocks.
- Bind `.await?` results to a variable before passing them on (`let body = response.text().await?;` then parse `body`).
- Behavior lives in a struct with an `impl` block; collaborators are traits, taken as generic parameters or `Box<dyn Trait>`.
- Lint support, if the team agrees: `max_width = 80` in `rustfmt.toml`.

## 6. PHP

- `declare(strict_types=1);` and braces on every control structure.
- Guard clauses at the top of methods; controllers delegate to Actions or Services.
- Classes are `final` (and `readonly` where possible), with constructor property promotion for injected interfaces.
- Lint support: Laravel Pint or PHP-CS-Fixer, whichever the repository already uses; PHP_CodeSniffer `Generic.Files.LineLength` for the 80-column limit.

## 7. Java and Kotlin

- Braces on every `if`, `else`, `for` and `while` (Java and Kotlin), even for one statement.
- `main` delegates to a `run` method that returns an exit code; services hold the logic.
- Kotlin: prefer `?: return` guards to nested `if` blocks.
- Classes are `final` by default with `private final` injected fields; records (Java) and data classes (Kotlin) for values.
- Lint support, if the team agrees: Checkstyle `LineLength` (max 80), `NeedBraces` and `NestedIfDepth` (Java); `max_line_length = 80` in `.editorconfig` for ktlint and detekt `NestedBlockDepth` (Kotlin).

## 8. C# / .NET

- Braces on every control statement; enforce with `csharp_prefer_braces = true` in `.editorconfig` (rule `IDE0011`) if the team agrees.
- Store `await` results in variables before deserializing them; pass `CancellationToken` through.
- Pattern matching (`args is ["check", var path]`) for argument dispatch instead of nested `if` blocks.
- `sealed` classes implementing `I`-prefixed interfaces, `private readonly` injected fields, records for values.
- Lint support, if the team agrees: `max_line_length = 80` in `.editorconfig` with a line-length analyzer the team already uses.

## 9. Dart and Flutter

- Braces on every control flow statement (lint `curly_braces_in_flow_control_structures`).
- Bind `await` results before decoding them.
- Collaborators are `abstract interface class` types passed to the constructor and kept in `final` fields.
- `dart format` already wraps at 80 columns; do not raise `page_width`.
- Flutter: extract a widget when `build()` nests deeper than three layout levels or mixes several concerns.

## 10. Frameworks

- **React:** function components and hooks (not classes); API clients and domain services beside them can be classes. In a component, hooks first, then derived values, then event handlers, then the returned JSX. No nested ternaries in JSX; return early for loading and error states.
- **Next.js:** pages and layouts fetch and compose; logic sits in server-only modules.
- **NestJS and Express:** controllers and route handlers only validate, call one service method and map the result.
- **FastAPI and Django:** handlers and views only parse, call a service and return; no business rules or queries in them.
- **Laravel:** one action per controller method, a few lines long, delegating to an Action or Service.
- **Axum:** handlers only extract, call a service and map the error type.
