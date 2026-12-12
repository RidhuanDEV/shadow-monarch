---
name: shadow-init
description: "Use when initializing a repository's AGENTS.md, CLAUDE.md and starter docs/ with rules for its stack (shadow init). Not for scaffolding a new app (/shadow-bootstrap) or eliciting a PRD from stakeholders (/shadow-discovery)."
---

# Shadow Init (`/shadow-init`): project rules, optional Shadow context and starter docs

Gives a repository three things, and changes nothing that is already written:

1. **Project rules in `AGENTS.md`** for every contributor: Project Overview, Tech Stack, Development Rules, Commands, Security and Documentation. The rules are concrete, per detected stack, condensed from the Shadow Monarch language guides ([stack-rules.json](references/stack-rules.json)).
2. **An optional Shadow Monarch block** below those sections, naming the skills and guides for this stack. Teammates without Shadow Monarch are told to ignore it.
3. **Starter documents** in `docs/`: `PRD.md`, `SRS.md`, `ARCHITECTURE.md`, `ERD.md`, `API.md`, `SECURITY.md`, `TESTING.md`, `DEPLOYMENT.md`, each created only when no file of that name exists.

`CLAUDE.md` imports `AGENTS.md` (`@AGENTS.md`), so the rules live in one place.

## Run

Paths start at the skills folder; pass the project folder.

```powershell
python shadow-init/scripts/shadow_init.py <project> --dry-run          # the plan: sections, block, docs, suggestions
python shadow-init/scripts/shadow_init.py <project> --dry-run --json   # the same plan for the agent to read
python shadow-init/scripts/shadow_init.py <project>                    # write
```

Options: `--skip-docs` (rules only), `--only AGENTS.md|CLAUDE.md` (one file, no docs), `--update` (also refresh the text between the block markers; a `.bak` copy is saved first).

## Workflow

1. **Plan.** Run `--dry-run`. Show the user the detected stack, the sections and docs that would be added, and the suggestions. Check the stack against the manifests: the script reads manifests and config only, so add nothing it did not find.
2. **Write** after the user agrees.
3. **Merge into existing sections.** For each `suggest for existing '## <Section>'` line, add only what the team's section lacks, inside that section, in its style. Never reword, reorder or delete the team's text. Skip a suggestion the team already covers in other words; if it contradicts a team rule, keep the team rule and report the conflict.
4. **Fill from evidence.** In every file listed under `fill from code evidence`, replace each `TODO(shadow-init)` with facts from the code, manifests, compose files, migrations, routes, CI and README. Write `Not verified:` for what cannot be confirmed and `Open question:` for decisions nobody has made. Never invent endpoints, tables, metrics or users. Touch only what this run created; existing documents stay as they are.
5. **Verify.** Search for `TODO(shadow-init)`; any left must be deliberate. Report the readiness level and what was not verified. These files are shared with the team: do not commit unless asked.

## Keeping docs current

The Documentation section written into `AGENTS.md` maps each kind of change to the document it affects, for example a new Redis, queue or third-party API to `ARCHITECTURE.md` and `DEPLOYMENT.md`, a migration to `ERD.md`, an endpoint to `API.md`. The affected document is updated in the same change; a change that touches none of those areas needs no documentation update. If the repository already has a document of the same name in `docs/` or at the root, in any letter case, the map points to that file and no new one is created.

## Guarantees

- Existing text is never changed or removed. Missing sections are added above the Shadow block; an existing section is left alone and its missing rules are only suggested.
- A second run changes nothing. Docs are never overwritten.
- `.env.example` contributes variable names only; values are never read into any file. `.env` is never read.
- No link is written through; drive roots and user profile folders are refused; no machine path or personal data is written.

Contract proof: `python -m unittest discover -s shadow-init/tests -v`.

## Reference Guide

| Reference | Topic | Load When |
| :--- | :--- | :--- |
| [stack-rules.json](references/stack-rules.json) | Per-stack development and security rules, each citing its source guide | Adding a stack, changing a rule, or merging rules into a team's section |
| [evaluations.md](evaluations.md) | Graded scenarios (`INIT-EVAL-01..07`) | Auditing this skill's behavior |
