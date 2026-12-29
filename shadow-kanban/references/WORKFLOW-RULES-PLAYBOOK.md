# Shadow Kanban — Complete Workflow Rules Playbook (`What` · `How-to` · `Case`)

Authoritative operational rulebook for AI coding agents and human teams using **Mini Kanban MCP** (23 tools), **Web UI**, **REST API**, and **FigCraft MCP**. Every rule below defines **What** the invariant is, **How-to** execute it correctly, and concrete **Case** scenarios (including edge cases and rejection signals).

---

## RULE-01 — Single Shared Hub & Strict Project Scope Isolation

- **What:** Run **one shared Mini Kanban server and PostgreSQL database** per machine or team (`hub.json`). Every project is strictly isolated by `project_id`, unique MCP server name (`mini-kanban-<slug>`), scoped API key (`mk_live_<prefix>_<secret>`), and per-project settings (`figcraftDir`, `requireFigcraftOnUi`, `wipLimit`, `defaultDodTemplate`, `leaseTtlMinutes`, `customLabels`). Never pass `projectId` or `tenantId` in LLM tool arguments.
- **How-to:**
  1. Run `python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" status --project-dir "."` first (`L0`).
  2. Follow the 4-case hub flow in `references/AUTO-BOOTSTRAP.md` (bound & running -> start Phase 1; new project on running hub -> `provision-project`; hub installed & stopped -> ask once to start existing hub, **never** suggest cloning a second hub/DB; hub not installed -> one-time setup).
  3. Bind both `AGENTS.md` and `CLAUDE.md` via `install-agents-snippet` so future sessions automatically use only `mini-kanban-<slug>` and `figcraftDir`.
  4. Rotate keys zero-downtime via `kanban_bootstrap.py rotate-project-key` without overwriting sibling `mini-kanban-*` entries.
- **Case:**
  - *Case 1A (Second project on stopped hub):* `AlphaApp` already exists in `Project/Mini Kanban` (stopped). Starting `ShadowCompany` asks one confirmation to start the existing hub, creates `SHADOW-CO` on the same DB under `mini-kanban-shadow-co`, and leaves `mini-kanban-alpha` untouched.
  - *Case 1B (Spoofed tenant argument):* Agent passes `projectId: "other-project"` to `create_task` -> server rejects with JSON-RPC `-32602` (`additionalProperties: false`).
  - *Case 1C (Stale path or port conflict):* `status` reports `stalePath: true` or `portConflictSuspected: true` -> re-register via `kanban_bootstrap.py register-hub` rather than starting a duplicate stack.

---

## RULE-02 — Living Traceability Chain (`PRD/SRS -> FR -> API -> ERD -> MOCK -> TASK`)

- **What:** Specifications, database tables (`ERD-*`), endpoint contracts (`API-*`), FigCraft mockups (`MOCK-*`), architectural decisions (`ADR-*`), and Kanban tasks (`TASK-*`) stay linked as one living graph. Breaking schema/spec changes automatically flag completed tasks with drift (`SPEC_UPDATED` / `ADR_OUTDATED`).
- **How-to:**
  1. Start every session with `get_project_context`, `get_kanban_board`, and `get_traceability_and_metrics`.
  2. Keep `prd`, `srs`, and `FR-*` current via `propose_or_update_spec`; keep tables via `upsert_erd_entity` and endpoints via `upsert_api_contract`; keep UI contracts via `upsert_mockup`.
  3. Organize work into `EPIC-*` and `SPRINT-*` via `manage_scrum_planning` (strictly max `1` `ACTIVE` sprint per project).
  4. Create tasks via `create_task` linked to relevant `frCodes`, active `ACCEPTED` `adrCodes`, `erdCodes`, `apiCodes`, `mockupCodes`, and `dependsOnCodes`. Omitting `dodChecklist` inherits `project.defaultDodTemplate`.
- **Case:**
  - *Case 2A (Breaking ERD column removal):* Dropping or changing the type of column `total_cents` on `ERD-ORDERS` automatically flags linked `DONE` tasks as `driftStatus: "SPEC_UPDATED"`.
  - *Case 2B (Second active sprint):* Calling `manage_scrum_planning` to set `SPRINT-2` to `ACTIVE` while `SPRINT-1` is `ACTIVE` fails with `409 Conflict` (`mk_sprints_one_active_idx`).
  - *Case 2C (Binding superseded ADR):* Creating or updating a task with `adrCodes: ["ADR-001"]` when `ADR-001` is `SUPERSEDED` is rejected (`400 Invalid`).

---

## RULE-03 — Updatable Task Dependencies (`dependsOnCodes`) & Relations on Every Task (DAG Integrity)

- **What:** Every task—regardless of current status—supports updating its dependencies (`dependsOnCodes`) and specification/design relations (`frCodes`, `adrCodes`, `mockupCodes`, `erdCodes`, `apiCodes`) through UI (`Ubah Detail`), REST (`PATCH /api/projects/{id}/tasks/{taskId}`), and MCP (`update_task_progress`) without recreating the card. The server enforces DAG acyclicity, unmet dependency guards, and absent-means-keep vs empty-array-means-clear semantics.
- **How-to:**
  1. **Add or replace relations:** Pass the complete desired array for the changed relation field (e.g. `dependsOnCodes: ["TASK-1", "TASK-2"]`, `frCodes: ["FR-AUTH-001"]`, `mockupCodes: ["MOCK-002"]`).
  2. **Keep existing relations untouched:** Omit the field when editing unrelated attributes (such as `title`, `storyPoints`, or `placement`).
  3. **Explicitly clear a relation list:** Pass an empty array (`dependsOnCodes: []`) intentionally.
  4. **Separate linked ADRs from complied ADRs:** Use `adrCodes` to maintain the task's linked architecture requirements; use `compliedAdrCodes` on `IN_REVIEW`/`DONE` receipts to attest active `ACCEPTED` ADR compliance.
  5. **Keep dependencies synced as plans evolve:** Whenever a task is split, a prerequisite refactor spawns, or a mockup/API contract is added, immediately update `dependsOnCodes` and relation links on affected cards so agents and humans never pick up blocked work prematurely.
- **Case:**
  - *Case 3A (Unmet dependency gate):* `TASK-2` has `dependsOnCodes: ["TASK-1"]` where `TASK-1` is `READY` -> moving `TASK-2` to `IN_PROGRESS`, `IN_REVIEW`, or `DONE` (or calling `claim_and_get_task_capsule`) is rejected with `BLOCKED_BY_DEPENDENCIES: complete TASK-1 first`.
  - *Case 3B (Transitive cycle rejection):* `TASK-1` depends on `TASK-2`, `TASK-2` on `TASK-3`; updating `TASK-3` with `dependsOnCodes: ["TASK-1"]` is rejected with `DAG_CYCLE_DETECTED: TASK-1 -> TASK-2 -> TASK-3 -> TASK-1`. Self-dependency (`TASK-1 -> TASK-1`) is likewise rejected.
  - *Case 3C (Metadata edit without wiping links):* Agent renames `TASK-5` title via `update_task_progress` without sending `frCodes`, `adrCodes`, `mockupCodes`, or `dependsOnCodes` -> all existing relations remain intact.
  - *Case 3D (Cancelling a prerequisite):* Moving `TASK-1` to `CANCELLED` while `TASK-2` depends on `TASK-1` warns in UI and keeps `TASK-2` blocked (`TASK-1` is not `DONE`) until `TASK-2`'s `dependsOnCodes` is updated or `TASK-1` is restored and completed.

---

## RULE-04 — Flexible Status Movement (Any-to-Any Across 7 Statuses) With Mandatory Guards

- **What:** Humans and agents may move any card to **any** of the 7 statuses (`BACKLOG`, `READY`, `IN_PROGRESS`, `BLOCKED`, `IN_REVIEW`, `DONE`, `CANCELLED`) across UI (drag-and-drop, `Pindahkan` menu, `Ubah Detail`), REST `PATCH`, and MCP `update_task_progress`. Freedom of movement never bypasses server-side safety guards: every sensitive transition requires explicit proof, reason, capacity, or dependency clearance.
- **How-to:**
  1. **Ordinary transitions** (`BACKLOG <-> READY`, `IN_PROGRESS -> BACKLOG/READY`, `CANCELLED -> BACKLOG/READY`, or same-column reorder): send `status`, `expectedVersion`, optional `placement`, and `idempotencyKey`. Moving out of `IN_PROGRESS` automatically releases the execution lease while preserving `startedAt` and work history.
  2. **Moving to `BLOCKED`:** always supply a factual `blockedReason` (what is blocking, who can unblock with `@mention`, next step). Releases execution lease while keeping assignee; auto-logs a `BLOCK_NOTE` comment.
  3. **Unblocking (`BLOCKED -> BACKLOG / READY / IN_PROGRESS / CANCELLED`):** resolve the root cause first, then move out of `BLOCKED`. Direct jump `BLOCKED -> IN_REVIEW` or `BLOCKED -> DONE` is rejected until unblocked first.
  4. **Requesting revision (`IN_REVIEW -> IN_PROGRESS`):** always supply `transitionReason` explaining required fixes. Preserves prior receipt evidence, re-checks WIP limit, and auto-logs a `REVISION_REQUEST` comment.
  5. **Moving to `IN_REVIEW` or `DONE`:** supply real `touchedFiles` and `verificationSummary` (or keep real existing receipt on the card), plus `gitCommitSha` / `compliedAdrCodes` / `reviewerLabel`. Before `DONE`, mark all `dodChecklist` items `done: true` and clear unmet `dependsOnCodes`.
  6. **Reopening `DONE` (`DONE -> BACKLOG / READY / IN_PROGRESS / BLOCKED / IN_REVIEW`):** always supply `transitionReason` (or `blockedReason` if moving to `BLOCKED`). Server increments `reopenCount`, preserves original `startedAt` and prior evidence, and logs a `REOPEN_NOTE` comment.
  7. **Cancelling & Restoring (`-> CANCELLED` / `CANCELLED -> any`):** supported in UI, REST, and MCP. Restoring never reactivates old leases or stale approvals.
- **Case:**
  - *Case 4A (Re-prioritizing started work):* Pulling `TASK-7` from `IN_PROGRESS` back to `BACKLOG` works cleanly, frees the WIP slot, clears `claimedByAgent`/`leaseExpiresAt`, and preserves `startedAt`.
  - *Case 4B (Silent reopen blocked):* Calling `update_task_progress` to move `DONE` card `TASK-1` back to `BACKLOG` without `transitionReason` fails with `REOPEN_REASON_REQUIRED`. Adding `transitionReason: "Regression found in Safari mobile"` succeeds and increments `reopenCount` to `1`.
  - *Case 4C (Revision preserves evidence):* Reviewer moves `TASK-9` from `IN_REVIEW` to `IN_PROGRESS` with `transitionReason: "Add null check in parser"` -> prior `touchedFiles` and `verificationSummary` stay visible and a `REVISION_REQUEST` comment is recorded.
  - *Case 4D (Blocked card cannot close directly):* Moving a `BLOCKED` card directly to `DONE` or `IN_REVIEW` fails with `Task is BLOCKED ... unblock to READY or IN_PROGRESS before review/completion`.

---

## RULE-05 — Persisted Card Ordering (`position`, `placement`, `orderVersion`) & 3-Way UI Parity

- **What:** Card order inside each column is a shared, server-persisted team state (`mk_tasks.position` spaced by `1000`, indexed on `(project_id, status, position, id)`, guarded by `project.orderVersion`). UI provides three equivalent ways to move/reorder cards (WCAG 2.2 SC 2.5.7): pointer/touch drag-and-drop, click-based `Pindahkan` dialog, and full keyboard operation with `aria-live="polite"` status announcements.
- **How-to:**
  1. Pass `placement: { mode: "first" | "last" | "before" | "after", anchorCode?: "TASK-X" }` and `expectedOrderVersion` on REST `PATCH` or MCP `update_task_progress`.
  2. In filtered views, always reference the actual neighbor `anchorCode` (`before`/`after`), never a visual array index.
  3. On mobile (`< 48rem`), use the single-column status switcher + `Pindahkan` button rather than horizontal cross-screen dragging.
  4. When temporary auto-sort (`Prioritas` or `Usia tertua`) is active, manual drag-reorder stays disabled with a 1-click **"Gunakan urutan manual"** switch.
  5. Never store shared team order in browser `localStorage`; never bump `version` or `orderVersion` for a zero-diff drop.
- **Case:**
  - *Case 5A (Persistent reorder across reloads):* Column `READY` holds `[A, B, C]`. Moving `C` with `placement: { mode: "before", anchorCode: "A" }` persists `[C, A, B]` in PostgreSQL so every reloaded client sees `[C, A, B]` without altering `startedAt`, assignee, or receipt.
  - *Case 5B (Stale anchor race):* User drags `TASK-4` before `TASK-23`, while teammate already moved `TASK-23` to `DONE` -> server returns `409 ANCHOR_NOT_IN_COLUMN`, leaves board consistent, and asks user to pick a new slot.
  - *Case 5C (Filtered insertion):* Filter hides `B` in `[A, B, C]`. Inserting `D` before `C` resolves against real sibling `C` on the server, yielding `[A, B, D, C]` without disturbing `B`.
  - *Case 5D (Accidental touch/cancel):* Nudging a card `< 6px` with mouse, scrolling on card body by finger, pressing `Escape`, or releasing outside the board cancels cleanly with zero mutation.

---

## RULE-06 — Real Implementation Receipts & Zero Fabricated Evidence

- **What:** Implementation receipts (`touchedFiles`, `verificationSummary`, `gitCommitSha`, `compliedAdrCodes`) are factual audit proof—never synthetic defaults. Placeholder paths (`docs/verified-by-owner.md`), canned summaries (`Verified in Mini Kanban UI`), path traversal (`..`), absolute/drive paths (`C:\`, `/etc`), and NUL bytes are strictly forbidden.
- **How-to:**
  1. Match evidence to work type before moving to `IN_REVIEW` or `DONE`:
     - **Code:** real repo-relative modified files + actual command(s) run, pass counts, and explicit `NOT_RUN` bounds.
     - **Design:** real `.figcraft` file path, page/node IDs, states covered, `design.audit` result, and 2-round PNG critique outcome.
     - **Document:** real spec/doc path/slug, version, and review outcome.
     - **Decision / UAT:** authorized human approver, artifact revision, and scenario evidence.
  2. Never send receipt fields on ordinary moves (`BACKLOG -> READY`, reorder, `BLOCKED`) so existing evidence is never overwritten or fabricated.
  3. In UI, dragging or clicking `Kirim Review` / `Tandai DONE` on a card without real evidence opens `MoveTaskDialog` with mandatory evidence fields and preserves user input if validation fails.
- **Case:**
  - *Case 6A (Fabricated evidence rejected):* Old script or client sends `touchedFiles: ["docs/verified-by-owner.md"]` or `verificationSummary: "Verified in Mini Kanban UI"` -> server rejects with `400 INVALID_IMPLEMENTATION_RECEIPT`.
  - *Case 6B (Path traversal rejected):* Agent sends `touchedFiles: ["../.env"]` -> server rejects with `400 File paths must be relative repository paths without .. traversal`.
  - *Case 6C (Drag to Review without receipt):* User drags `TASK-12` (no receipt yet) onto `IN_REVIEW` -> UI opens the Evidence Form dialog; cancelling keeps `TASK-12` in its original column with zero fake files created.

---

## RULE-07 — Atomic WIP Enforcement, Execution Leases, Concurrency & Idempotency Replay

- **What:** `wipLimit` is enforced atomically inside a database transaction (`SELECT ... FROM mk_projects FOR UPDATE`) whenever a card enters `IN_PROGRESS` (via `ClaimTaskLease`, REST, or MCP). Active agent leases block conflicting agents (`LEASE_HELD_BY_OTHER`), while `idempotencyKey` guarantees safe retry replay without duplicate writes or silent payload mutation.
- **How-to:**
  1. Track both **Active WIP** (`IN_PROGRESS` against `wipLimit`) and **In-Flow WIP** (`IN_PROGRESS + BLOCKED + IN_REVIEW`).
  2. Always pass `expectedVersion` and a unique `idempotencyKey` on mutations. If a network timeout leaves outcome uncertain, retry with the **exact same `idempotencyKey` and payload**; for any edited payload, generate a new `idempotencyKey`.
  3. When using multiple parallel subagents or worktrees on one project, assign a distinct `agentSessionId` per worker and enforce strict `1` active ticket per worker.
  4. Use `releaseLease: true` (or UI `Lepas Lease`) to release an agent lease cleanly without erasing `startedAt`. `OWNER`/`ADMIN` can override stale/stuck leases.
- **Case:**
  - *Case 7A (Concurrent last-slot race):* `wipLimit = 1`, `IN_PROGRESS` is empty. Two clients simultaneously start `TASK-1` and `TASK-2` -> transaction lock guarantees exactly one wins; the second receives `409 WIP_LIMIT_REACHED: IN_PROGRESS is full (1/1)`.
  - *Case 7B (Timeout retry replay vs conflict):* Request with `idempotencyKey: "move-42-07"` commits, response drops. Exact retry replays stored `Task` with identical `version` and zero extra audit/status rows. Sending a different target status with `"move-42-07"` fails with `409 IDEMPOTENCY_KEY_REUSED_WITH_DIFFERENT_PAYLOAD`.
  - *Case 7C (Cross-agent lease protection):* Agent A claims `TASK-10`; while lease is active, Agent B (different key) calls `update_task_progress` -> rejected with `409 LEASE_HELD_BY_OTHER`.
  - *Case 7D (SSE during active drag):* SSE frames arriving while the user is dragging pause board invalidation (no jumping drop targets) and reconcile automatically right after drop; stale SSE sequence numbers (`seq <= lastSeq`) are ignored.

---

## RULE-08 — ADR Supersession HITL Gate & Automatic Refactor Spawning

- **What:** Replacing an `ACCEPTED` ADR never silently edits code or drops old tasks. Supersession previews exact blast radius (`DONE`/`IN_REVIEW` -> spawn `P0 REFACTOR` to `BACKLOG`, `IN_PROGRESS` -> `BLOCKED` + `ADR_OUTDATED`, `BACKLOG`/`READY` -> relink to new ADR) and requires explicit human `approve:adr` authorization.
- **How-to:**
  1. Draft the replacement ADR via `propose_or_update_spec` (`kind: "ADR"`, `supersedesAdrId`, `>= 2` `optionsConsidered`).
  2. Run `supersede_adr_and_analyze_impact`.
  3. If response returns `HITL_APPROVAL_REQUIRED`, stop and ask the Monarch to review and approve in the Web UI (`Tab 2 -> Living PRD/SRS & ADR`).
  4. After approval, claim the spawned `REFACTOR` capsule (`claim_and_get_task_capsule`) — superseded ADRs are excluded from `activeAdrs` automatically.
- **Case:**
  - *Case 8A (Unauthorized agent approve attempt):* Builder key lacking `approve:adr` calls `supersede_adr_and_analyze_impact` with `executeApprove: true` -> returns `HITL_APPROVAL_REQUIRED` preview without mutating ADRs or tasks.
  - *Case 8B (Capsule hygiene after supersession):* `ADR-002` supersedes `ADR-001` -> spawned `TASK-3 REFACTOR` capsule lists `ADR-002` in `activeAdrs`, `ADR-001` in `excludedSupersededAdrs`, and inherits `touchedFiles` from `TASK-1`.

---

## RULE-09 — Collaboration (`add_task_comment`, `@mentions`, Reviewer) & Honest Flow Metrics

- **What:** Review feedback, blocker notes, reopen reasons, and `@mentions` live on the card (`mk_task_comments`) under strict project-membership access control. Flow metrics (Active WIP, In-Flow WIP, Oldest Review/Blocked Age, Cycle Time P50/P85 + sample size `n`, Unique Completed vs Completion Events & Reopens) are derived exclusively from real persisted tasks and `mk_task_status_events`.
- **How-to:**
  1. Set `reviewerLabel` when submitting a card to `IN_REVIEW`.
  2. Post structured discussion via UI `Detail -> Komentar & Catatan Review` or MCP `add_task_comment` (`COMMENT | REVISION_REQUEST | BLOCK_NOTE | REOPEN_NOTE | APPROVAL_NOTE`). Mentions (`@email` or `@handle`) are extracted and deduplicated automatically.
  3. Inspect `get_traceability_and_metrics` (MCP) or `Tab 4 -> Scrum, RTM & Metrics` (UI) during standups/retros. Never fabricate metrics when `cycleTimeSampleSize === 0` (report *"Belum cukup sampel"*).
- **Case:**
  - *Case 9A (Revoked member privacy):* Member is removed from project via `RemoveProjectMember` -> subsequent `GET /comments` immediately fails (`404`/`403`) so private comments never leak.
  - *Case 9B (Reopen accounting):* `TASK-4` finishes, reopens with reason, and finishes again -> metrics show `completedUniqueCount: 1`, `completedEventsCount: 2`, `reopenEventsCount: 1` (distinguishing real throughput from rework).
  - *Case 9C (Duplicate mentions):* Comment containing `"@lead@example.test please check @lead@example.test"` stores `mentions: ["lead@example.test"]` once.

---

## RULE-10 — Mandatory UI/UX/FigCraft Gate, Git Commit Sync, `PROGRESS.md` & External Backups

- **What:** UI/layout work requires loading the complete design + anti-slop + live web inspiration + frontend/a11y skill stack, syncing `.figcraft` wireframes + clickable prototype + `MOCK-*` before `DONE`, syncing Git commits (`sync_git_commits`), exporting secret-free `docs/PROGRESS.md`, and keeping `pg_dump` backups outside Git.
- **How-to:**
  1. Before editing any `.figcraft` file or frontend UI (`.tsx`, `.css`, etc.), load every skill/reference in `SKILL.md`'s **Mandatory UI / UX / Frontend / FigCraft Skill & Inspiration Gate**, inspect 2–3 patterns from live references (`21st.dev`, `ui.shadcn.com/examples`, `mobbin.com`), update `.figcraft` (`0 high` `design.audit` + `>= 2` PNG taste rounds + 4 Audience-Ready Baseline Gates), and call `upsert_mockup`.
  2. Run `sync_git_commits` (1–50 commits) after commits referencing `TASK-*` and act on any `adrComplianceAlerts`.
  3. Refresh `docs/PROGRESS.md` via `export_progress_markdown` once at PR/integration time (not on every parallel WIP commit) and verify zero secrets/tokens appear.
  4. Run `.\backend\scripts\backup_kanban.ps1` pointing to external `backupDir` configured in gitignored `.kanban-local.json`.
- **Case:**
  - *Case 10A (Stale mockup gate):* New React dialog/board control ships without updating `.figcraft` or `MOCK-*` -> task must stay `IN_REVIEW` until `.figcraft` + `MOCK-*` sync and visual review pass.
  - *Case 10B (Commit touches outdated file):* `sync_git_commits` ingests a commit editing a file belonging to an `ADR_OUTDATED` `DONE` task -> surfaces `adrComplianceAlerts` naming task, commit SHA, ADR code, and overlapping files.
  - *Case 10C (Secret-free snapshot):* Project has active `mk_live_...` keys -> `export_progress_markdown` outputs status counts, metrics, ADRs, and task rows with zero API keys, `.env` values, or passwords.

---

## RULE-11 — Design Artifact Lifecycle (`ACTIVE`/`ARCHIVED`) & Atomic Link Migration (`MK-09`)

- **What:** Every `MOCK-*` contract carries an explicit `lifecycleStatus` (`ACTIVE` | `ARCHIVED`). `ARCHIVED` mockups are automatically excluded from agent execution capsules (`claim_and_get_task_capsule`) and design link migrations. Moving a `.figcraft` file or remapping node IDs runs through `migrate_design_links` (or `POST /api/projects/{id}/mockups/migrate`) with dry-run conflict preview and all-or-nothing atomic apply.
- **How-to:**
  1. Archive obsolete screens via `PATCH /api/projects/{id}/mockups/{code}/lifecycle` (`lifecycleStatus: "ARCHIVED"`) rather than deleting history.
  2. When renaming or splitting a `.figcraft` file, first call `migrate_design_links` with `dryRun: true`, `oldFigcraftPath`, `newFigcraftPath`, `nodeMappings`, `expectedMockupVersions`, and `expectedTaskVersions`.
  3. Resolve every `MISSING_NODE_MAPPING` and `VERSION_CONFLICT` before calling with `dryRun: false`. Any single conflict aborts the entire transaction (zero hidden partial writes).
- **Case:**
  - *Case 11A (Q18 atomic rollback on missing node + stale task):* Migrating `./designs/v1.figcraft -> ./designs/v2.figcraft` omits `MOCK-002` node mapping while `TASK-1` bumped from `v1` to `v2` -> server reports both conflicts and leaves `MOCK-001` untouched at `v1.figcraft`.
  - *Case 11B (Archived mockup exclusion):* Archiving `MOCK-003` removes it from `claim_and_get_task_capsule` so AI agents never build against deprecated screens.

---

## RULE-12 — Policy Profiles, Batch SP Planning & Human Revision Approval Gates (`MK-10`, `MK-11`)

- **What:** Projects choose a policy profile (`GENERAL` | `SOLO_STRICT` | `STAGED_APPROVAL`) and `batchPolicy` (`maxSp`, `maxLightTasks`, `maxHeavyTasks`, `heavySpThreshold`, `lightLabels`, `requireEstimate`) without forcing one global limit across all teams. Human approvals (`POST /api/projects/{id}/approvals`, `OWNER`/`ADMIN` only) pin approved revisions of `DOCUMENT`, `MOCKUP`, and `ERD` artifacts; any subsequent revision automatically flips approval status to `STALE`.
- **How-to:**
  1. Call `validate_batch_plan` (MCP) or `POST /api/projects/{id}/batch-validate` (UI Tab 4) before committing a batch in `SOLO_STRICT` or `STAGED_APPROVAL` projects.
  2. Estimate every card explicitly (`storyPoints > 0`) in strict profiles; never guess `0 SP` as a light task.
  3. Inspect `approvals` in `get_project_context` or Tab 6 (`Persetujuan Revisi Artefak — Human Only`). Never attempt to approve on behalf of the Monarch via MCP; ask the Monarch to click `Setujui vN` in the Web UI.
  4. Review the interactive Dependency DAG Graph (`Tab 4`) to spot unmet blockers and verify cycle-free chains (`DAG_CYCLE_DETECTED`).
- **Case:**
  - *Case 12A (Q19 exact boundary vs distinct violations):* Under `SOLO_STRICT` (`maxSp: 21`, `maxLightTasks: 4`), 4 light cards totaling `21 SP` pass (`allowed: true`). Adding `1 SP` (`22 SP`) triggers `BATCH_SP_EXCEEDED`; choosing 5 light cards totaling `19 SP` triggers `BATCH_LIGHT_COUNT_EXCEEDED` cleanly.
  - *Case 12B (Q20 heavy mix & unestimated guard):* Mixing 1 heavy card (`>= 8 SP`) with another card triggers `BATCH_HEAVY_MIX_FORBIDDEN`; selecting a `0 SP` card triggers `ESTIMATE_REQUIRED`. `GENERAL` projects continue allowing flexible mixes.
  - *Case 12C (Q21 revision invalidates approval):* Owner approves `MOCK-010 v1`; updating `MOCK-010` to `v2` automatically marks the approval `STALE` and blocks `STAGED_APPROVAL` tasks linked to `MOCK-010` from starting/completing until a human re-approves `v2`.

---

## RULE-13 — Bulk Task Edit (`ATOMIC`/`PARTIAL`) & Secret-Free Config Export/Restore (`MK-15`)

- **What:** Multi-card metadata updates (`priority`, `sprintCode`, `epicCode`, `assigneeLabel`, `storyPoints`, `labels`) use `bulk_edit_tasks` / `POST /api/projects/{id}/tasks/bulk` with per-card `expectedVersion`, dry-run preview, and explicit `ATOMIC` (all-or-nothing) or `PARTIAL` execution modes. Project configuration export (`export_project_config` / `GET /api/projects/{id}/config-export`) produces portable JSON strictly free of secrets, API keys, passwords, emails, and machine-local paths (`figcraftDir`, `repoUrl` credentials).
- **How-to:**
  1. Always run `bulk_edit_tasks` with `dryRun: true` first to surface version conflicts and invalid fields per card.
  2. Use `mode: "ATOMIC"` whenever cards must move sprints/labels together; use `mode: "PARTIAL"` only for independent metadata cleanups. Never attempt to bulk-bypass `IN_REVIEW`/`DONE` evidence or DoD guards.
  3. Export portable project policy/column/DoD templates with `export_project_config` and restore into another project via `POST /api/projects/{id}/config-import` (`OWNER`/`ADMIN`).
- **Case:**
  - *Case 13A (Q25 atomic rollback):* Bulk edit contains 2 cards; card 2 has stale `expectedVersion` -> `mode: "ATOMIC"` sets `rolledBack: true`, `appliedCount: 0`, leaving card 1 untouched in PostgreSQL.
  - *Case 13B (Zero secret or local-path leak):* Exporting a project with active `mk_live_...` keys and `figcraftDir: C:\Users\...\secret.figcraft` emits zero `mk_live_`, zero emails, and omits `figcraftDir`/`repoUrl`.

---

## RULE-14 — Swimlanes, Custom Columns, Automation Loop Breaker, Portfolio Isolation & Large Boards (`MK-16`–`MK-20`)

- **What:** Scale controls protect team data integrity across larger boards and multiple projects: visual swimlanes never silently mutate assignee/epic (`MK-16`); disabling a column containing cards requires mapping to an enabled status while preserving status-event history (`MK-17`); automation rules enforce dry-run simulation, mutual-trigger loop halting (`LOOP_STOPPED`), and human-decision lockouts (`BLOCKED_HUMAN_GATE`, `MK-18`); cross-project Portfolio (`/portfolio`) is strictly user-session scoped by `mk_project_members` and never exposed to single-project MCP keys (`MK-19`); large boards load progressively per column while distinguishing page end from true column end (`MK-20`).
- **How-to:**
  1. Use visual swimlanes (`Per Epic`, `Per Assignee`, `Per Prioritas`) for triage only; change assignee/epic explicitly via `Detail` or `Edit Massal`.
  2. Call `update_column_config` (or Tab 6 `Kolom Tersuai`) with `statusMapping` whenever disabling a non-empty optional column (`BACKLOG` and `DONE` remain mandatory). If a card move returns `COLUMN_DISABLED`, reload board policy immediately.
  3. Configure automation via `manage_automation_rules` (`LIST`, `UPSERT`, `DELETE`, `SIMULATE`) and always run `SIMULATE` to verify zero cycles (`loopStopped: false`).
  4. Use `GET /api/portfolio` (human Web UI `/portfolio`) for authorized cross-project oversight; never share or aggregate cross-project data over a single-project MCP key.
  5. Use `GET /api/projects/{id}/tasks?status=...&limit=...&offset=...` (`totalPerStatus`, `hasMorePerStatus`) or the board's `"Muat lebih banyak"` control on large columns; rely on `MoveTaskDialog`'s `"Akhir kolom penuh"` rather than assuming page end equals column end.
- **Case:**
  - *Case 14A (Q26 visual swimlane safety):* Grouping board by `Per Assignee` displays lanes cleanly without mutating `assigneeLabel` during cross-lane moves.
  - *Case 14B (Q27 disabled column protection):* Disabling `BLOCKED` while 1 card sits in `BLOCKED` without `statusMapping` fails with `COLUMN_MAPPING_REQUIRED`; supplying `{"BLOCKED": "READY"}` migrates the card, preserves `mk_task_status_events` history, and rejects subsequent moves into `BLOCKED` with `COLUMN_DISABLED`.
  - *Case 14C (Q28 mutual-trigger loop & human gate):* Rule A (`pong -> ADD_LABEL ping`) + Rule B (`ping -> ADD_LABEL pong`) halts immediately with `loopStopped: true` and `LOOP_STOPPED` log; attempting to automate `ADR_ACCEPT`, `ARTIFACT_APPROVE`, or `MOVE_STATUS -> DONE/IN_REVIEW` fails with `BLOCKED_HUMAN_GATE`.
  - *Case 14D (Q29 cross-project zero leak):* Project Alpha and Secret Beta both have `TASK-1`. User A (member of Alpha only) queries `/api/portfolio?q=TASK-1` -> sees `totalProjects: 1`, `totalTasks: 1`, and zero counts/titles/links from Secret Beta.
  - *Case 14E (Q30 progressive large-board paging):* Column `BACKLOG` holds 13 cards; requesting `limit=5, offset=0` returns 5 cards with `totalPerStatus.BACKLOG = 13` and `hasMorePerStatus.BACKLOG = true`, while `MoveTaskDialog` targets the full column accurately.
