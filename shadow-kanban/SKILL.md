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
3. **Step 0C — Interactive Interview, First-Initial Design Token Lock & `AGENTS.md` + `CLAUDE.md` Scope Binding:**
   - Ask the Monarch for project goals, MVP boundaries, roles, target stack, project-specific `figcraftDir`, and confirm the external backup locator (`.kanban-local.json`, outside Git).
   - If the project has UI screens and no approved `DESIGN.md`/`tokens.css` yet, ALSO run the **Mandatory First-Initial Design Interview** (`shadow-design/SKILL.md`: Color Hunt/palette token source, font family + explicit `H1`/`H2`/`H3`/`Body`/`Caption`/`Mono` sizes, **multi-select** internet inspiration galleries including `Color Hunt`, `21st.dev`, `shadcn/ui`, `Mobbin`, `Header.design`/`Landdding`/`Recent.design`, `Fontshare`/Google Fonts, `Awwwards`/`Dribbble`, and 100% custom component + Light/Dark policy) before drawing FigCraft or writing frontend code.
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
   - Keep `dependsOnCodes` and all spec/design relations (`frCodes`, `adrCodes`, `mockupCodes`, `erdCodes`, `apiCodes`) up to date on **every task** via `update_task_progress` (absent field = keep current; explicit `[]` = clear; cycles rejected with `DAG_CYCLE_DETECTED`; `SUPERSEDED` ADRs rejected).
5. **Phase 5 — Implementation Loop (Flexible Status + Guards, Ordering, Evidence & UI-Sync):**
   - Claim one ticket with `claim_and_get_task_capsule` (atomic `wipLimit` check + execution lease; blocks with `409` if `dependsOnCodes` are unmet or `IN_PROGRESS` is full). Obey ONLY `activeAdrs`, linked `erdEntities`, `apiContracts`, and `mockups`.
   - Move cards freely to **any** of the 7 statuses (`BACKLOG`, `READY`, `IN_PROGRESS`, `BLOCKED`, `IN_REVIEW`, `DONE`, `CANCELLED`) and set exact column position (`placement: { mode: "first" | "last" | "before" | "after", anchorCode? }`, `expectedOrderVersion`) via `update_task_progress` — always obeying the mandatory guards in [references/WORKFLOW-RULES-PLAYBOOK.md](references/WORKFLOW-RULES-PLAYBOOK.md) (real `touchedFiles` + `verificationSummary` + complete `dodChecklist` on `IN_REVIEW`/`DONE`; `blockedReason` on `BLOCKED`; `transitionReason` on `IN_REVIEW -> IN_PROGRESS` revision or `DONE` reopen; `releaseLease: true` to hand back lease; `BLOCKED` must unblock before `IN_REVIEW`/`DONE`).
   - Record review/blocker/revision discussions and `@mentions` with `add_task_comment` (23 MCP tools total; zero `projectId`/`tenantId` args).
   - Use Fase 2 & 3 governance/scale MCP tools as needed: `migrate_design_links` (dry-run + atomic FigCraft migration, `MK-09`), `validate_batch_plan` (`SOLO_STRICT` 21 SP / 4 light / 1 heavy / unestimated guard, `MK-10`), `bulk_edit_tasks` (`ATOMIC`/`PARTIAL` bulk metadata updates with per-card version checks, `MK-15`), `export_project_config` (secret-free & local-path-free JSON export, `MK-15`), `update_column_config` (custom labels & mandatory status mapping when disabling columns containing cards, `MK-17`), and `manage_automation_rules` (simulation, loop breaker, and human-gate protection, `MK-18`). Human-only artifact approvals (`POST /api/projects/{id}/approvals`, `MK-11`) and cross-project Portfolio (`/portfolio`, `MK-19`) stay strictly on authenticated human sessions — never automated or exposed on single-project MCP keys.
   - Implement minimal verified changes and run project checks. If the task added or modified UI screens/states, complete the **Mandatory UI / UX / Frontend / FigCraft Skill & Inspiration Gate** below, sync the corresponding `.figcraft` page/frame (`design.audit` + 2-round PNG taste review), and update `MOCK-*` via `upsert_mockup`.
   - Report progress with `update_task_progress` including real `touchedFiles`, factual `verificationSummary`, `gitCommitSha`, `compliedAdrCodes`, `expectedVersion`, `idempotencyKey`, and completed `dodChecklist` (zero fabricated placeholder paths/summaries).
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
3. **Live Web Design, Palette & Component Inspiration (Internet Lookup):**
   - On a project's first initial UI setup, ask via multi-select `ask_question` which internet sources to consult, then execute real `search_web` / browser lookups against the chosen sources from `antislop-ui/references/DESIGN-INSPIRATION-SOURCES.md` and `shadow-monarch/reference/UI_UX_Design_Knowledge_Base_v2_Art_Direction_Web_Mobile_ID.md` §24.3–24.5: **`colorhunt.co`** / **`coolors.co`** / **`realtimecolors.com`** (palettes), **`21st.dev`** (UI components/blocks), **`ui.shadcn.com/examples`** (app/dashboard layouts), **`mobbin.com`** & **`pageflows.com`** (web/mobile flows), **`header.design`** (nav/header), **`recent.design`** / **`godly.website`** / **`landdding.com`** (layout rhythm & landing), **`jiro.build`** (section prompts), and **`fontshare.com`** / **`fonts.google.com`** / **`fontinlogo.com`** (type pairing & `H1`–`Caption` scales).
   - Extract curated palette hexes (calibrated & verified via `antislop-human/contrast-check.py` for Light & Dark AA) plus 2–3 structural/interaction patterns, rebuild strictly with semantic tokens (`0` hardcoded colors outside `tokens.css` and `0` unthemed OS `<select>`/date popups even inside `components/ui/`, verified by `ui_primitive_check.py`), and state in one line which sources were consulted (or note explicitly if offline/blocked — never fabricate).
   - Run **at least 2 visual polish rounds** on exported FigCraft PNG screenshots AND a **closed-loop live browser PNG check** (`1440px`/`768px`/`390px`/Dark Mode) on the built frontend. Never rely on `design.audit` score or `jsdom` alone, and always **re-open** `DESIGN.md`, `tokens.css`, and active UI skills after context compaction or backend -> UI phase transitions.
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

## Production Workflow Rules & Edge-Case Guardrails (`What` · `How-to` · `Case`)

Load [references/WORKFLOW-RULES-PLAYBOOK.md](references/WORKFLOW-RULES-PLAYBOOK.md) for the complete 14-rule operational specification (`RULE-01`–`RULE-14` with concrete `What`, `How-to`, and `Case` scenarios). Core non-negotiable guardrails:

1. **ADR Supersession HITL Gate (`RULE-08`):** When changing an `ACCEPTED` ADR, call `supersede_adr_and_analyze_impact` first. Without `approve:adr` scope, it returns `HITL_APPROVAL_REQUIRED` — pause and let the Monarch approve in the Web UI.
2. **Optimistic Concurrency, Atomic WIP, Leases & Idempotency Replay (`RULE-05`, `RULE-07`):** Pass `expectedVersion`, `expectedOrderVersion` (when reordering via `placement`), and `idempotencyKey` on `update_task_progress`. Identical retries replay safely; payload mismatch with the same key returns `409`. Respect atomic `wipLimit` (`WIP_LIMIT_REACHED`) and active leases (`LEASE_HELD_BY_OTHER`); use `releaseLease: true` to release cleanly.
3. **Strict Implementation Receipt & Zero Fabricated Evidence (`RULE-06`):** `IN_REVIEW` and `DONE` require non-empty real repo-relative `touchedFiles` (no `..`, no drive letters, no NUL bytes, no placeholder `docs/verified-by-owner.md`) and a factual `verificationSummary` (no canned `Verified in Mini Kanban UI`). Ordinary moves omit receipt fields so existing evidence is never overwritten.
4. **Flexible Status Movement With Mandatory Guards (`RULE-04`):** Cards can move to any of the 7 statuses (`BACKLOG`, `READY`, `IN_PROGRESS`, `BLOCKED`, `IN_REVIEW`, `DONE`, `CANCELLED`) across UI, REST, and MCP, provided mandatory guards pass: `blockedReason` on `BLOCKED`, `transitionReason` on `IN_REVIEW -> IN_PROGRESS` revision or `DONE` reopen, real receipt + complete DoD on `IN_REVIEW`/`DONE`, and unblocking `BLOCKED` cards (especially `ADR_OUTDATED`) to `READY`/`IN_PROGRESS` before `IN_REVIEW`/`DONE`.
5. **Updatable Dependencies & Spec Relations on Every Task (`RULE-03`):** Maintain `dependsOnCodes`, `frCodes`, `adrCodes`, `mockupCodes`, `erdCodes`, and `apiCodes` on every task without recreating cards. Absent field = keep existing links; explicit `[]` = clear; `DAG_CYCLE_DETECTED` and `BLOCKED_BY_DEPENDENCIES` are strictly enforced; never link `SUPERSEDED` ADRs.
6. **Secret-Free Snapshots & External Backups (`RULE-10`):** `docs/PROGRESS.md` must never contain API keys, passwords, tokens, or `.env` values. Database dumps stay outside Git via `.kanban-local.json` and `backup_kanban.ps1` (additive-only).
7. **Multi-User Role Boundaries, Comments & Honest Flow Metrics (`RULE-09`):** Respect `OWNER`, `ADMIN`, `MEMBER`, and `VIEWER`. Never attempt to widen MCP scopes, inject `projectId`/`tenantId` arguments, activate a second concurrent `ACTIVE` sprint, or fabricate flow metrics when `cycleTimeSampleSize === 0`. Use `add_task_comment` for structured review/blocker/reopen notes with deduplicated `@mentions`.
8. **Mandatory UI-Change -> FigCraft Craft, Prototype & Field-Parity Gate (`RULE-10`):** Never close a UI feature or layout-change task as `DONE` while the project's `.figcraft` wireframes/flow, clickable prototype wires, or `MOCK-*` metadata remain stale, or before completing the **Mandatory UI / UX / Frontend / FigCraft Skill & Inspiration Gate** (loading `shadow-design` + `FIGCRAFT.md`/`STATES.md`/`impeccable`/`ui-ux-pro-max`, `antislop*`, `shadow-frontend`, `shadow-accessibility`, `modern-web-guidance`, plus live web inspiration such as `21st.dev`). Update the `.figcraft` file non-destructively (preserve existing node IDs, keep `variables` + component sets bound, include Detail/Modal/Mobile/States, wire `proto.interaction.add` + check `flows > 0`, verify backend-to-FigCraft field parity), run `design.audit` (`0 high` findings) plus **at least 2 visual polish rounds** on exported PNG screenshots using the 7-question taste critique (never trust the audit score alone), save the `.figcraft` file, and call `upsert_mockup` so future agents and audiences inherit complete, interactive visual contracts.
9. **Operational Resilience, Governance & Scale (`RULE-01`, `RULE-07`, `RULE-10`–`RULE-14`):** Use `kanban_bootstrap.py rotate-project-key` for zero-downtime key rotation (never overwriting sibling `mini-kanban-*` entries), check `stalePath` / `portConflictSuspected` from `status`, refresh `docs/PROGRESS.md` at PR/integration time, require distinct `agentSessionId` + `1` ticket per parallel subagent/worktree, exclude `ARCHIVED` mockups from active capsules (`RULE-11`), enforce `SOLO_STRICT`/`STAGED_APPROVAL` batch & human-approval revision gates (`RULE-12`), verify `ATOMIC` bulk edits & secret-free/local-path-free JSON config exports (`RULE-13`), and respect non-mutating visual swimlanes, disabled-column status mapping, automation loop/human-gate breakers, and user-scoped Portfolio isolation (`RULE-14`).

## Reference Guide

| Topic / Artifact | Load Reference |
| :--- | :--- |
| Complete Workflow Rules Playbook (`RULE-01`–`RULE-14`: `What`, `How-to`, `Case`) | [references/WORKFLOW-RULES-PLAYBOOK.md](references/WORKFLOW-RULES-PLAYBOOK.md) |
| Automated bootstrap for Mini Kanban & FigCraft MCP | [references/AUTO-BOOTSTRAP.md](references/AUTO-BOOTSTRAP.md) |
| Opt-in `AGENTS.md` workflow snippet for target repositories | [references/AGENTS-SNIPPET.md](references/AGENTS-SNIPPET.md) |
| Graded evaluation scenarios & failure red flags | [evaluations.md](evaluations.md) |
