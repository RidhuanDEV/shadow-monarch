---
name: shadow-prompt
description: "Use when the user types /shadow-prompt or wants a guided question menu that picks skills and references before work starts. Not for tasks already clearly stated."
---

# Shadow Prompt

A question menu that turns answers into a fixed load list. The mapping is data in [MENU.md](references/MENU.md), so
the choice of skills does not depend on the router guessing.

## How to run it

1. Ask with the host's question tool, one question at a time, using the options exactly as MENU.md lists them. Keep
   the free-text "Other". With no question tool, print the `<question>` block from the route protocol and wait.
2. Get the next question or the final list from the script, passing every answer so far (multi answers as `1,3`):
   ```bash
   python "<skills>/shadow-prompt/scripts/prompt_menu.py" show 1 1 1
   ```
   Without Python, follow the `next:` links in MENU.md by hand and add up the `load:` entries.
3. When the menu ends, the script returns `load` (skills), `references` (exact files) and a `brief`. Fill the brief
   with the user: ask for each missing line, one at a time, and keep lines they already gave. Show the finished
   prompt in one block and let them correct it.
4. Open every `SKILL.md` in `load` and every file in `references` before producing anything. Skills without listed
   references are read through their Reference Guide. End with the load receipt.

## Rules

- "Other" means the menu did not cover it: route the typed text normally and say so.
- Never invent an option, skip a listed skill silently, or ask again for an answer already given.
- A menu answer is a choice of expertise, not approval to deploy, push, delete or spend.
- The menu fixes which skills are chosen. It cannot prove they were opened: the receipt and the tool log do that.

## Reference Guide

| Task | Read |
|---|---|
| Questions, options and the skills each one loads | [MENU.md](references/MENU.md) |
| Checking this skill | [evaluations.md](evaluations.md) |

## Decision checks

- MUST select specialists from both the task surface and domain context.
- MUST NOT activate a UI-specific skill for a document or API task solely because the sector is governmental.
- MUST treat None as mutually exclusive with substantive multi-select answers.
- MUST validate the final reference set against available installation paths and report missing dependencies explicitly.
- MUST preserve explicit user intent when menu shortcuts conflict or cannot represent it.
- SHOULD ask only the smallest unresolved question and reuse answers already supplied.
