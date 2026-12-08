---
name: shadow-init
description: "Use when initializing a repository's AGENTS.md or CLAUDE.md with Shadow context for its stack (shadow init). Not for scaffolding a new app (/shadow-bootstrap)."
---

# Shadow Init (`/shadow-init`) — Optional project context for AGENTS.md and CLAUDE.md

Adds one optional block that tells agents which Shadow skills and language guides fit this repository. Teammates without Shadow Monarch are told to ignore it.

## Run

Paths start at the skills folder; pass the project folder.

```powershell
python shadow-init/scripts/shadow_init.py <project> --dry-run   # show the block and what would happen
python shadow-init/scripts/shadow_init.py <project>             # create or append
```

1. Run `--dry-run` first and show the user the block and the actions.
2. Write after the user agrees. These files are shared with the team, so do not commit them unless asked.
3. Check the detected stack against the manifests. The script reads manifests only; add nothing it did not find.

## Guarantees

- Existing text is never changed or removed. A file without the block gets it appended; a missing file is created.
- A second run changes nothing. `--update` refreshes only the text between the markers and keeps a `.bak` copy.
- No link is written through; drive roots and user profile folders are refused; no machine path or personal data is written.
- If `CLAUDE.md` already imports `@AGENTS.md`, it is left alone.

Contract proof: `python -m unittest discover -s shadow-init/tests -v`.

## Reference Guide

| Reference | Topic | Load When |
| :--- | :--- | :--- |
| [evaluations.md](evaluations.md) | Graded scenarios (`INIT-EVAL-01..03`) | Auditing this skill's behavior |
