# AGENTS.md Snippet for Mini Kanban MCP Projects

Add this section to the target project's root `AGENTS.md` (opt-in after user confirmation):

```markdown
## Mini Kanban & FigCraft MCP Workflow

- Source of truth: Mini Kanban MCP (`POST /api/mcp`, 15 narrow tools authenticated via project-scoped `mk_live_...` Bearer API key stored outside Git).
- Always run `get_project_context`, `get_kanban_board`, and `get_traceability_and_metrics` before coding.
- Keep living schema and API contracts current via `upsert_erd_entity` (`ERD-*`) and `upsert_api_contract` (`API-*`), and manage `EPIC-*`/`SPRINT-*` (max 1 `ACTIVE` sprint) via `manage_scrum_planning`.
- Whenever a task adds or updates UI screens, tabs, dialogs, or states, update the project's `.figcraft` file via `figcraft` MCP (`design.audit` + PNG visual check) and register/refresh `MOCK-*` via `upsert_mockup` before marking the task `DONE`.
- Claim one ticket with `claim_and_get_task_capsule`; follow only `activeAdrs` (`ACCEPTED`), linked `erdEntities`, `apiContracts`, and `figcraft://node/{id}` mockup contracts, respecting `dependsOnCodes` guards.
- Never pass `projectId` or `tenantId` arguments to MCP tools.
- On `IN_REVIEW`/`DONE`, submit an Implementation Receipt (`touchedFiles`, `verificationSummary`, `gitCommitSha`, `compliedAdrCodes`) and complete every `dodChecklist` item.
- On ADR changes, run `supersede_adr_and_analyze_impact` and wait for human approval (`HITL_APPROVAL_REQUIRED`).
- Sync team commits with `sync_git_commits` and refresh `docs/PROGRESS.md` via `export_progress_markdown` (zero secrets).
- Backups live outside Git: configure `.kanban-local.json` (gitignored) from `.kanban-local.example.json` and run `backup_kanban.ps1`.
```
