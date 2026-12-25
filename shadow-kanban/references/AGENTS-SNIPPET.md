# AGENTS.md Snippet for Mini Kanban MCP Projects

Add this section to the target project's root `AGENTS.md` (opt-in after user confirmation):

```markdown
## Mini Kanban & FigCraft MCP Workflow

- Source of truth: Mini Kanban MCP (`POST /api/mcp`, authenticated via project-scoped `mk_live_...` Bearer API key stored outside Git).
- Always run `get_project_context` and `get_kanban_board` before coding.
- Claim one ticket with `claim_and_get_task_capsule`; follow only `activeAdrs` (`ACCEPTED`) and linked `figcraft://node/{id}` mockup contracts.
- Never pass `projectId` or `tenantId` arguments to MCP tools.
- On `IN_REVIEW`/`DONE`, submit an Implementation Receipt (`touchedFiles`, `verificationSummary`, `gitCommitSha`, `compliedAdrCodes`).
- On ADR changes, run `supersede_adr_and_analyze_impact` and wait for human approval (`HITL_APPROVAL_REQUIRED`).
- Sync team commits with `sync_git_commits` and refresh `docs/PROGRESS.md` via `export_progress_markdown` (zero secrets).
- Backups live outside Git: configure `.kanban-local.json` (gitignored) from `.kanban-local.example.json` and run `backup_kanban.ps1`.
```
