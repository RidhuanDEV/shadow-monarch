---
name: shadow-kanban
description: "Use when building apps tracked by Mini Kanban MCP, FigCraft mockups, living PRD/SRS/ADR, and Git sync. Not for standalone PRDs."
---

# shadow-kanban

End-to-end engineering workflow connecting **Mini Kanban MCP**, **FigCraft MCP** mockups, **Living PRD/SRS/ADR**, **Git commit sync**, and secret-free **`docs/PROGRESS.md`** snapshots.

## Step 0 — Prerequisite Check & User Interview (Mandatory)

Before creating specs, mockups, or Kanban tasks:

1. **Check BOTH MCP servers:**
   - `mini-kanban` MCP (`POST /api/mcp` with a project-scoped `mk_live_...` Bearer API key).
   - `figcraft` MCP (for UI wireframes, design tokens, and `figcraft://node/{id}` contracts).
   - If `mini-kanban` is unavailable, ask the Monarch for the endpoint/connection setup or pause.
   - If `figcraft` is missing or disconnected, **stop the mockup phase** and instruct the Monarch to install or connect FigCraft MCP first before proceeding with UI design contracts.
2. **Interactive interview:** Ask the Monarch for project goals, MVP boundaries, roles, target stack, and repo-relative backup locator (`.kanban-local.json`) before creating specs or tasks. Never assume unapproved features or database providers.
3. **Opt-in `AGENTS.md` snippet:** Offer the snippet from [references/AGENTS-SNIPPET.md](references/AGENTS-SNIPPET.md) to add to the target repository's `AGENTS.md` so future agent sessions follow the same protocol.

## End-to-End Workflow (Phases 1–6)

1. **Phase 1 — Context Sync:** Call `get_project_context` and `get_kanban_board` to load project summary, members, active `ACCEPTED` ADRs only, and current column counts.
2. **Phase 2 — Living PRD/SRS & FR Nodes:** Use `propose_or_update_spec` (`kind: "DOCUMENT" | "REQUIREMENT"`) to maintain `prd`, `srs`, and `FR-*` nodes with Gherkin acceptance criteria. Always include `idempotencyKey`.
3. **Phase 3 — FigCraft Mockup Contract:** Design screens in FigCraft MCP, then register lightweight metadata via `upsert_mockup` (`figcraftPath`, `figcraftPage`, `figcraftNodeId`, `uiStateContract`). Never upload binary images into the database.
4. **Phase 4 — ADR & Kanban Planning:** Propose architectural decisions with `propose_or_update_spec` (`kind: "ADR"`). Split approved scope into `BACKLOG` or `READY` cards using `create_task` linked to `frCodes`, active `adrCodes`, and `mockupCodes`.
5. **Phase 5 — Implementation Loop:**
   - Claim one ticket with `claim_and_get_task_capsule` (30-minute lease). Obey ONLY `activeAdrs` and linked `mockups`.
   - Implement minimal verified changes and run project checks.
   - Report progress with `update_task_progress` including mandatory `touchedFiles`, `verificationSummary`, `gitCommitSha`, and `compliedAdrCodes`.
6. **Phase 6 — Git Commit Sync, `PROGRESS.md`, & Backup:**
   - Run `sync_git_commits` (max 50 commits) to link team commits mentioning `TASK-*` and inspect `adrComplianceAlerts`.
   - Call `export_progress_markdown` to refresh `docs/PROGRESS.md` (secret-free).
   - Remind the Monarch to run `.\backend\scripts\backup_kanban.ps1` (writing to an external `backupDir` configured in `.kanban-local.json`, outside Git).

## 6 Production Edge-Case Guardrails

1. **ADR Supersession HITL Gate:** When changing an `ACCEPTED` ADR, call `supersede_adr_and_analyze_impact` first. Without `approve:adr` scope, it returns `HITL_APPROVAL_REQUIRED` — pause and let the Monarch approve in the Web UI.
2. **Optimistic Concurrency & Leases:** Pass `expectedVersion` on `update_task_progress` and `propose_or_update_spec`. On lease conflict or `409`/version mismatch, re-fetch the capsule instead of overwriting blindly.
3. **Strict Implementation Receipt & Path Hygiene:** `IN_REVIEW` and `DONE` require non-empty relative `touchedFiles` (no `..`, no drive letters, no null bytes) and a factual `verificationSummary`.
4. **`BLOCKED` Task Protection:** Never move a `BLOCKED` task directly to `IN_REVIEW`/`DONE` or bypass `ADR_OUTDATED` alerts reported by `sync_git_commits`. Resolve the upstream ADR first.
5. **Secret-Free Snapshots & External Backups:** `docs/PROGRESS.md` must never contain API keys, passwords, tokens, or `.env` values. Database dumps stay outside Git via `.kanban-local.json` and `backup_kanban.ps1` (additive-only).
6. **Multi-User Role Boundaries:** Respect `OWNER`, `ADMIN`, `MEMBER`, and `VIEWER`. Never attempt to widen MCP scopes or inject `projectId`/`tenantId` arguments into MCP tool calls.

## Reference Guide

| Topic / Artifact | Load Reference |
| :--- | :--- |
| Opt-in `AGENTS.md` workflow snippet for target repositories | [references/AGENTS-SNIPPET.md](references/AGENTS-SNIPPET.md) |
| Graded evaluation scenarios & failure red flags | [evaluations.md](evaluations.md) |
