---
name: shadow-kanban
description: "Use when building apps tracked by Mini Kanban MCP, FigCraft mockups, living PRD/SRS/ADR, and Git sync. Not for standalone PRDs."
---

# shadow-kanban

End-to-end engineering workflow connecting **Mini Kanban MCP**, **FigCraft MCP** mockups, **Living PRD/SRS/ADR**, **Git commit sync**, and secret-free **`docs/PROGRESS.md`** snapshots.

## Step 0 — Automated Onboarding, Prerequisite Check & User Interview

Run the read-only probe first (`L0`):

```powershell
python "shadow-kanban/scripts/kanban_bootstrap.py" status --project-dir "."
```

*(Prefix scripts with the skills directory when invoked from a target project; keep `--project-dir` pointing at the project.)*

1. **Step 0A — Single Shared Mini Kanban Hub (`https://github.com/RidhuanDEV/mini-kanban`):**
   - Run **one shared Mini Kanban server + PostgreSQL database** per machine/team (`%LOCALAPPDATA%\MiniKanban\hub.json` / `~/.config/mini-kanban/hub.json`). Every project is strictly isolated via `project_id`, unique MCP server name `mini-kanban-<slug>` (e.g. `mini-kanban-shadow-co`), and per-project settings (`figcraftDir`, `defaultDodTemplate`, `leaseTtlMinutes`, `wipLimit`).
   - Follow the 4-case flow in [references/AUTO-BOOTSTRAP.md](references/AUTO-BOOTSTRAP.md):
     - *Hub running + project already bound* -> proceed directly to Phase 1 (0 setup questions).
     - *Hub running + new project* -> register the new project inside the existing hub via `provision-project` (`mini-kanban-<slug>`, never overwriting other projects' keys) and bind `AGENTS.md` + `CLAUDE.md`.
     - *Hub installed (`hub.neverSuggestDuplicateClone: true`) but stopped* -> ask **one confirmation** to start the existing hub (`start_kanban_hub.ps1` + API/UI, preserving all data). **Never suggest cloning a second Mini Kanban or second database.**
     - *Hub not installed* -> offer `(Recommended)` one-time auto-setup of the shared hub (`prepare-env`, Docker Postgres 18, migrate, seed, register `hub.json`, `provision-project`), remote URL, or `Other`.
2. **Step 0B — FigCraft MCP (`https://github.com/storytold/figcraft`):**
   - If `figcraft` MCP is missing or disconnected, **stop the UI mockup phase** and ask via the host's question tool: `(Recommended)` install `figcraft-cli` from `https://github.com/storytold/figcraft` (`cargo build --release -p figcraft-cli` or release binary) and register it via `kanban_bootstrap.py register-figcraft-mcp`, skip mockups (non-UI project; set `requireFigcraftOnUi: false`), or `Other` (manual install from `https://getartcraft.com/apps/figcraft`).
   - Remind the user if the host needs a one-time MCP reload or *Preferences → Integrations → AI agents* toggle in FigCraft GUI mode.
3. **Step 0C — Interactive Interview & `AGENTS.md` + `CLAUDE.md` Scope Binding:**
   - Ask the Monarch for project goals, MVP boundaries, roles, target stack, project-specific `figcraftDir`, and confirm the external backup locator (`.kanban-local.json`, outside Git).
   - After approval, additively write the project-bound block from [references/AGENTS-SNIPPET.md](references/AGENTS-SNIPPET.md) into **both `AGENTS.md` and `CLAUDE.md`** using `python "shadow-kanban/scripts/kanban_bootstrap.py" install-agents-snippet --project-dir "." --project-code "<CODE>" --project-name "<NAME>" --mcp-server-name "mini-kanban-<slug>" --figcraft-dir "<dir>"` (backs up existing files; never touches text outside markers).

## End-to-End Workflow (Phases 1–6)

1. **Phase 1 — Context Sync & Per-Project Settings:** Call `get_project_context` (reads `projectSettings`: `figcraftDir`, `requireFigcraftOnUi`, `defaultDodTemplate`, `leaseTtlMinutes`, `wipLimit`), `get_kanban_board` (with optional `sprintCode`/`epicCode` filters), and `get_traceability_and_metrics`. Use `update_project_settings` (`agent:architect`) to keep project-specific rules synced inside this project's isolated scope.
2. **Phase 2 — Living PRD/SRS, FR, ERD & API Contracts:**
   - Use `propose_or_update_spec` (`kind: "DOCUMENT" | "REQUIREMENT"`) to maintain `prd`, `srs`, and `FR-*` nodes with Gherkin acceptance criteria.
   - Maintain living database tables (`ERD-*`) via `upsert_erd_entity` (columns, PK/FK, indexes, RLS, relations) — breaking schema changes automatically flag linked `DONE` tasks with `SPEC_UPDATED`.
   - Maintain living endpoint contracts (`API-*`) via `upsert_api_contract` linked to `frCodes` and `erdCodes` (`MOCK-* ↔ API-* ↔ ERD-*`). Always include `idempotencyKey`.
3. **Phase 3 — FigCraft Mockup Contract & Mandatory UI-Sync Gate:** Before touching any `.figcraft` file or UI screen, load the complete stack in **Mandatory UI / UX / Frontend / FigCraft Skill & Inspiration Gate** below (design, anti-slop, live web component inspiration, and frontend/a11y references). Design screens in FigCraft MCP, run `design.audit` AND at least 2 screenshot taste-review rounds using the 7 questions in `visual-direction-and-taste.md` (never trust `design.audit` score alone), then register lightweight metadata via `upsert_mockup` (`figcraftPath`, `figcraftPage`, `figcraftNodeId`, `uiStateContract`). Never upload binary images into the database. **Whenever any task adds or changes UI screens, tabs, dialogs, or visual states**, update the project's `.figcraft` file via `figcraft` MCP and call `upsert_mockup` (`MOCK-*`) BEFORE marking the UI task `DONE`.
4. **Phase 4 — ADR & Agile Scrum Planning:**
   - Propose architectural decisions with `propose_or_update_spec` (`kind: "ADR"`).
   - Organize `EPIC-*` and `SPRINT-*` (max 1 `ACTIVE` sprint per project, goals, dates, capacity, retrospectives) using `manage_scrum_planning`.
   - Split approved scope into `BACKLOG` or `READY` cards using `create_task` linked to `epicCode`, `sprintCode`, `storyPoints`, `dependsOnCodes`, `dodChecklist`, `frCodes`, active `adrCodes`, `erdCodes`, `apiCodes`, and `mockupCodes`.
5. **Phase 5 — Implementation Loop (DAG, DoD & UI-Sync Enforced):**
   - Claim one ticket with `claim_and_get_task_capsule` (30-minute lease; blocks with `409` if `dependsOnCodes` are unmet). Obey ONLY `activeAdrs`, linked `erdEntities`, `apiContracts`, and `mockups`.
   - Implement minimal verified changes and run project checks. If the task added or modified UI screens/states, complete the **Mandatory UI / UX / Frontend / FigCraft Skill & Inspiration Gate** below, sync the corresponding `.figcraft` page/frame (`design.audit` + 2-round PNG taste review), and update `MOCK-*` via `upsert_mockup`.
   - Report progress with `update_task_progress` including mandatory `touchedFiles`, `verificationSummary`, `gitCommitSha`, `compliedAdrCodes`, and completed `dodChecklist` (all items must be done before `DONE`).
6. **Phase 6 — Git Commit Sync, `PROGRESS.md`, & Backup:**
   - Run `sync_git_commits` (max 50 commits) to link team commits mentioning `TASK-*` and inspect `adrComplianceAlerts`.
   - Call `export_progress_markdown` to refresh `docs/PROGRESS.md` (secret-free).
   - Remind the Monarch to run `.\backend\scripts\backup_kanban.ps1` (writing to an external `backupDir` configured in `.kanban-local.json`, outside Git).

## Mandatory UI / UX / Frontend / FigCraft Skill & Inspiration Gate

Before creating or updating any `.figcraft` file, wireframe, mockup, or UI/UX/Frontend screen (`.tsx`, `.jsx`, `.vue`, `.svelte`, `.css`, `.html`), open EVERY applicable skill and reference below with real tool calls (knowing a skill name is not loading it):

1. **Design, Taste, Tokens & FigCraft (`shadow-design` + audited `T1` packs):**
   - `shadow-design/SKILL.md`
   - `shadow-design/references/figcraft-mcp.md` (includes the **4 Audience-Ready Baseline Gates**: Token/Component-First, Complete Screen Matrix, Clickable Prototype, Field Parity)
   - `shadow-design/references/visual-direction-and-taste.md` (5-line direction brief, 2–3 structural layout explorations, 7-question PNG taste review)
   - `shadow-design/references/visual-refinement-review.md` (9-pass anti-slop redline for redesigns/refinements)
   - `shadow-design/references/ux-flow-routing.md` (when updating multi-screen user flows)
   - Vendored `T1` Markdown playbooks (read-only; ignore upstream CLI/hook mentions): `external-upstreams/figma-design-system-handoff/FIGCRAFT.md`, `STATES.md`, `MEASUREMENTS_CHECKLIST.md`; `external-upstreams/impeccable/craft-floor.md`, `critique-rubric.md`, `polish.md`, `component-review.md`, `mode-operate.md`; `external-upstreams/ui-ux-pro-max/references/pro-rules.md` & `quick-reference.md`; `external-upstreams/designer-skills/` (`design-systems`, `interaction-design`, `prototyping-testing`, `visual-critique`).
2. **Anti-Slop Craft Filter (`antislop*`):**
   - `antislop/SKILL.md` (Purpose Test, Liveliness Bar, Delivery Gate)
   - `antislop-ui/SKILL.md` + matching pattern reference (`antislop-ui/references/DASHBOARD-PATTERNS.md` or `LANDING-PATTERNS.md`) + `antislop-ui/references/DESIGN-INSPIRATION-SOURCES.md`
   - `antislop-layoutmobile/SKILL.md` (breakpoints, overflow, `44x44px` tap targets)
   - `antislop-human/SKILL.md` (contrast, 5 interactive states, `:focus-visible`, pointer/disabled)
   - `antislop-copywriting/SKILL.md` (clear ID/EN microcopy, zero slop headlines)
3. **Live Web Design & Component Inspiration (Internet Lookup):**
   - Consult curated sources from `antislop-ui/references/DESIGN-INSPIRATION-SOURCES.md` and `shadow-monarch/reference/UI_UX_Design_Knowledge_Base_v2_Art_Direction_Web_Mobile_ID.md` §24.3–24.5: **`21st.dev`** (UI components/blocks), **`ui.shadcn.com/examples`** (app/dashboard layouts), **`mobbin.com`** & **`pageflows.com`** (web/mobile flows), **`header.design`** (nav/header), **`recent.design`** / **`godly.website`** / **`landdding.com`** (layout rhythm & landing), **`jiro.build`** (section prompts), and **`fontinlogo.com`** (type pairing).
   - Extract 2–3 structural/interaction patterns, rebuild strictly with the project's semantic tokens (never clone pixels, brand, or copy), and state in one line which sources were consulted (or note explicitly if offline/blocked — never fabricate).
   - Run **at least 2 visual polish rounds** on exported FigCraft PNG screenshots using the 7-question taste critique in `visual-direction-and-taste.md`. Never rely on `design.audit` score alone.
4. **Audience-Ready Baseline, Prototype & Field-Parity Gates (for FigCraft Baseline):**
   - **Token & Component-First:** create Light/Dark `variables` (`variable.createCollection`, `variable.create`, `variable.bind`) and Page `00` component sets/variants (`component.createSet`) before drawing screens.
   - **Complete Screen Matrix:** cover Entry/Auth, Project Switcher, Main Views (`1440px` desktop + `390px` mobile), **Click Detail Drawer/Modal** for every clickable entity, **Create/Edit Form Modals**, **Destructive Confirm**, RBAC (`VIEWER`/denied), `Empty`, `Loading`, `Error`, and `409 Conflict/Drift`.
   - **Clickable Prototype:** wire flows with `proto.flow.add` and `proto.interaction.add` (`navigate`, `openOverlay`, `closeOverlay`, `back`), verify `flows > 0` and zero dead links via `inspect_document`, and support standalone audience preview via `file.exportPrototypeHtml`.
   - **Backend-to-FigCraft Field Parity:** verify every persisted schema/API field (such as `descriptionMd`, `acceptanceCriteriaMd`, `verificationSummary`, `retroSummaryMd`) has a visible read/edit surface in both FigCraft and UI specs (or mark `DEFERRED` explicitly).
5. **Frontend, Accessibility & Browser Verification Chain:**
   - `shadow-frontend/SKILL.md` + `references/01-component-contract-and-exceptions.md` + `references/03-component-api-and-design-handoff.md` + `references/06-ui-quality-gates.md`
   - `shadow-accessibility/SKILL.md` (WCAG 2.2 AA, ARIA, keyboard nav)
   - `modern-web-guidance/SKILL.md` (Baseline APIs, Core Web Vitals)
   - `shadow-browser/SKILL.md` (Playwright/rendered verification when browser checks are allowed)
6. **Receipt Accountability:** Every UI/UX/Frontend/FigCraft turn MUST prove these files were genuinely opened via the route receipt (`Loaded: ... | References: ... | Skipped: ...`).

## 7 Production Edge-Case Guardrails

1. **ADR Supersession HITL Gate:** When changing an `ACCEPTED` ADR, call `supersede_adr_and_analyze_impact` first. Without `approve:adr` scope, it returns `HITL_APPROVAL_REQUIRED` — pause and let the Monarch approve in the Web UI.
2. **Optimistic Concurrency & Leases:** Pass `expectedVersion` on `update_task_progress` and `propose_or_update_spec`. On lease conflict or `409`/version mismatch, re-fetch the capsule instead of overwriting blindly.
3. **Strict Implementation Receipt & Path Hygiene:** `IN_REVIEW` and `DONE` require non-empty relative `touchedFiles` (no `..`, no drive letters, no null bytes) and a factual `verificationSummary`.
4. **`BLOCKED` Task Protection:** Never move a `BLOCKED` task directly to `IN_REVIEW`/`DONE` or bypass `ADR_OUTDATED` alerts reported by `sync_git_commits`. Resolve the upstream ADR first.
5. **Secret-Free Snapshots & External Backups:** `docs/PROGRESS.md` must never contain API keys, passwords, tokens, or `.env` values. Database dumps stay outside Git via `.kanban-local.json` and `backup_kanban.ps1` (additive-only).
6. **Multi-User Role Boundaries & DAG/DoD Integrity:** Respect `OWNER`, `ADMIN`, `MEMBER`, and `VIEWER`. Never attempt to widen MCP scopes, inject `projectId`/`tenantId` arguments, bypass `dependsOnCodes` cycles/guards, activate a second concurrent `ACTIVE` sprint, or mark `DONE` with unchecked `dodChecklist` items.
7. **Mandatory UI-Change -> FigCraft Craft, Prototype & Field-Parity Gate:** Never close a UI feature or layout-change task as `DONE` while the project's `.figcraft` wireframes/flow, clickable prototype wires, or `MOCK-*` metadata remain stale, or before completing the **Mandatory UI / UX / Frontend / FigCraft Skill & Inspiration Gate** (loading `shadow-design` + `FIGCRAFT.md`/`STATES.md`/`impeccable`/`ui-ux-pro-max`, `antislop*`, `shadow-frontend`, `shadow-accessibility`, `modern-web-guidance`, plus live web inspiration such as `21st.dev`). Update the `.figcraft` file non-destructively (preserve existing node IDs, keep `variables` + component sets bound, include Detail/Modal/Mobile/States, wire `proto.interaction.add` + check `flows > 0`, verify backend-to-FigCraft field parity), run `design.audit` (`0 high` findings) plus **at least 2 visual polish rounds** on exported PNG screenshots using the 7-question taste critique (never trust the audit score alone), save the `.figcraft` file, and call `upsert_mockup` so future agents and audiences inherit complete, interactive visual contracts.
8. **Operational Resilience (Key Rotation, Stale Hub, Parallel Branches & Subagents):** Use `kanban_bootstrap.py rotate-project-key` for zero-downtime key rotation (never overwriting sibling `mini-kanban-*` entries), check `stalePath` / `portConflictSuspected` from `status`, refresh `docs/PROGRESS.md` at PR/integration time to avoid parallel-branch conflicts, and require distinct `agentLabel` + `1` ticket per parallel subagent/worktree (see [references/AUTO-BOOTSTRAP.md](references/AUTO-BOOTSTRAP.md)).

## Reference Guide

| Topic / Artifact | Load Reference |
| :--- | :--- |
| Automated bootstrap for Mini Kanban & FigCraft MCP | [references/AUTO-BOOTSTRAP.md](references/AUTO-BOOTSTRAP.md) |
| Opt-in `AGENTS.md` workflow snippet for target repositories | [references/AGENTS-SNIPPET.md](references/AGENTS-SNIPPET.md) |
| Graded evaluation scenarios & failure red flags | [evaluations.md](evaluations.md) |
