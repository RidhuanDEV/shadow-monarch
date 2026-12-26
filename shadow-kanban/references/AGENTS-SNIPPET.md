# AGENTS.md & CLAUDE.md Snippet for Mini Kanban MCP Projects

Add this marked section to the target project's root `AGENTS.md` and `CLAUDE.md` (opt-in after user confirmation; populated automatically by `kanban_bootstrap.py install-agents-snippet`):

```markdown
## Mini Kanban & FigCraft MCP Workflow (Isolated Project Scope)

- **Bound Project:** `{{PROJECT_CODE}}` ({{PROJECT_NAME}})
- **MCP Server:** `{{MCP_SERVER_NAME}}` (`POST /api/mcp` on the single shared Mini Kanban hub; authenticated via project-scoped `mk_live_...` Bearer API key stored outside Git — never use another project's `mini-kanban-*` server).
- **Project FigCraft Folder:** `{{FIGCRAFT_DIR}}` (only edit/reference `.figcraft` files belonging to `{{PROJECT_CODE}}`).
- **Progress Snapshot:** `{{PROGRESS_FILE}}` (secret-free export via `export_progress_markdown`).
- Always run `get_project_context` (loads per-project `projectSettings`: `figcraftDir`, `defaultDodTemplate`, `leaseTtlMinutes`, `wipLimit`), `get_kanban_board`, and `get_traceability_and_metrics` before coding.
- Keep living schema and API contracts current via `upsert_erd_entity` (`ERD-*`) and `upsert_api_contract` (`API-*`), and manage `EPIC-*`/`SPRINT-*` (max 1 `ACTIVE` sprint) via `manage_scrum_planning`.
- Use `update_project_settings` (`agent:architect`) to sync per-project rules (`figcraftDir`, `requireFigcraftOnUi`, `repoUrl`, `defaultBranch`, `defaultDodTemplate`, `leaseTtlMinutes`, `customLabels`).
- Whenever a task adds or updates UI screens, tabs, dialogs, or states, FIRST load the full UI/UX/Frontend craft stack (`shadow-design` with `figcraft-mcp.md`, `visual-direction-and-taste.md`, `visual-refinement-review.md`, and vendored `T1` packs `FIGCRAFT.md`/`STATES.md`, `impeccable/craft-floor.md` + `critique-rubric.md`, `ui-ux-pro-max/references/pro-rules.md`; `antislop` and `antislop-ui` with `DESIGN-INSPIRATION-SOURCES.md` and matching pattern reference; `antislop-layoutmobile`, `antislop-human`, `antislop-copywriting`; `shadow-frontend`, `shadow-accessibility`, and `modern-web-guidance`), consult live web component/design inspiration (`21st.dev`, `ui.shadcn.com/examples`, `mobbin.com`, `header.design`, `recent.design`, `landdding.com` — extract 2–3 structural patterns rebuilt with project tokens, never clone, declare consulted URLs or note if offline), enforce the **4 Audience-Ready Baseline Gates** (Light/Dark `variables` + component sets, complete matrix incl. Detail Drawer/Modal + Create/Edit/Confirm Modals + Mobile `390px` + Empty/Loading/Error/Conflict/RBAC, clickable `proto.flow.add` + `proto.interaction.add` with `file.exportPrototypeHtml` support, and backend-to-FigCraft field parity), update `{{FIGCRAFT_DIR}}/*.figcraft` via `figcraft` MCP with `design.audit` (`0 high`) plus **>= 2 PNG visual taste-review rounds** (never trust `design.audit` score alone), and register/refresh `MOCK-*` via `upsert_mockup` before marking the task `DONE`.
- Claim one ticket with `claim_and_get_task_capsule`; follow only `activeAdrs` (`ACCEPTED`), linked `erdEntities`, `apiContracts`, and `figcraft://node/{id}` mockup contracts, respecting `dependsOnCodes` guards.
- Never pass `projectId` or `tenantId` arguments to MCP tools.
- On `IN_REVIEW`/`DONE`, submit an Implementation Receipt (`touchedFiles`, `verificationSummary`, `gitCommitSha`, `compliedAdrCodes`) and complete every `dodChecklist` item.
- On ADR changes, run `supersede_adr_and_analyze_impact` and wait for human approval (`HITL_APPROVAL_REQUIRED`).
- Sync team commits with `sync_git_commits` and refresh `{{PROGRESS_FILE}}` via `export_progress_markdown` (zero secrets).
- Backups live outside Git: configure `.kanban-local.json` (gitignored) from `.kanban-local.example.json` and run `backup_kanban.ps1`.
```
