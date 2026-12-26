# Auto-Bootstrap Guide: Single Shared Mini Kanban Hub & FigCraft MCP

Use this playbook during **Step 0** of `/shadow-kanban`. **Architecture Rule:** Run **one shared Mini Kanban server and database** per machine/team; isolate every project inside that single hub via `project_id`, unique MCP server names (`mini-kanban-<slug>`), per-project settings (`figcraftDir`, `defaultDodTemplate`, `leaseTtlMinutes`), and scoped `AGENTS.md` + `CLAUDE.md` bindings.

Always ask for confirmation before cloning repositories, building binaries, starting containers, or writing MCP config files (`L4_HIGH_IMPACT`).

## Security Rules (Non-Negotiable)

- **Never ask users to paste passwords into chat.** For fresh local installs, `kanban_bootstrap.py prepare-env` generates random secrets directly into gitignored `backend/.env`.
- **Never echo `.env` values or plaintext `mk_live_...` API keys.** `kanban_bootstrap.py provision-project` writes the key directly into the host MCP config under `mini-kanban-<slug>` (backing up the existing file first) and prints only `keyPrefix`.
- **Never overwrite another project's MCP key:** always use a unique server name per project (`mini-kanban-<slug>`, e.g., `mini-kanban-shadow-co`). Both JSON (`antigravity`, `gemini`, `claude`) and TOML (`codex`) configs are updated additively.
- **No recursive deletes:** backups stay additive (`*.bak.<timestamp>`).

## Step 0 — Read-Only Hub & Project Binding Check (`L0`)

```powershell
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" status --project-dir "."
```

Inspect `hub`, `apiReady`, `projectBinding`, `locator`, and `mcpConfigs`.

## Step 0A — 4-Case Shared Hub Flow (`https://github.com/RidhuanDEV/mini-kanban`)

Follow the exact matching case — **never suggest cloning a second Mini Kanban or second database when `hub.neverSuggestDuplicateClone` is `true`:**

1. **Hub running + project already bound** (`apiReady: true`, `projectBinding.projectCode` set, `agentsMdSynced: true`, `claudeMdSynced: true`): proceed directly to Phase 1 without asking setup questions.
2. **Hub running + new project** (`apiReady: true`, project not yet bound): register the new project inside the **existing shared hub** (`provision-project` with `--server-name mini-kanban-<slug>` and `--figcraft-dir`), then bind `AGENTS.md` and `CLAUDE.md`.
3. **Hub installed (`hub.kanbanRootExists: true`) but stopped (`apiReady: false`):** ask **one short confirmation** to start the existing shared hub (`.\backend\scripts\start_kanban_hub.ps1` + API/UI; preserves all existing data, runs pre-migration backup when configured), then provision & bind the project. Do **not** offer a duplicate clone.
4. **Hub not installed anywhere (`hub.kanbanRootExists: false`):** ask via the host's question tool:
   - `(Recommended)` Auto-setup one shared Mini Kanban hub from `https://github.com/RidhuanDEV/mini-kanban` (clone once, `prepare-env`, start Docker Postgres 18, migrate, seed, start API/UI, register in `hub.json`, then `provision-project` for this project).
   - Connect to an existing remote Mini Kanban URL.
   - `Other` — manual setup.

### Commands When Provisioning a Project on the Shared Hub

```powershell
# Only once when hub is not yet installed:
git clone https://github.com/RidhuanDEV/mini-kanban.git "<hub-dir>"
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" prepare-env --kanban-dir "<hub-dir>" --project-dir "." --project-code "SHADOW-CO" --figcraft-dir "designs/shadow-company"

# Starting an existing stopped hub (preserves all projects & data):
powershell -File "<hub-dir>\backend\scripts\start_kanban_hub.ps1"

# Binding ANY new project to the shared hub (unique mini-kanban-<slug>, never overwrites other projects):
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" provision-project `
  --kanban-dir "<hub-dir>" `
  --project-dir "." `
  --project-code "SHADOW-CO" `
  --project-name "ShadowCompany" `
  --figcraft-dir "designs/shadow-company" `
  --mcp-config "<host-mcp-config>"
```

## Step 0B — FigCraft MCP (`https://github.com/storytold/figcraft`)

If `figcraft` MCP is missing or disconnected, ask via the host's question tool:

1. `(Recommended)` Install `figcraft-cli` from `https://github.com/storytold/figcraft` (per [docs/mcp.md](https://github.com/storytold/figcraft/blob/main/docs/mcp.md)) and register `figcraft` in the host MCP config with backup.
2. Skip the UI mockup phase (backend/CLI project with no UI; set `requireFigcraftOnUi: false` in project settings).
3. `Other` — user installs manually from `https://getartcraft.com/apps/figcraft`.

```powershell
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" register-figcraft-mcp --mcp-config "<host-mcp-config.json>" --figcraft-bin "<path-to-figcraft-cli>"
```

### Required One-Time User Notes

- **Reload MCP once:** most AI hosts (Antigravity, Claude Code/Desktop, Cursor, Codex) require reloading/restarting the MCP session once after editing MCP config JSON/TOML.
- **FigCraft GUI mode (optional):** if connecting to the desktop app rather than headless CLI mode, open *Preferences → Integrations → AI agents* in FigCraft once.

## Step 0C — Project Interview & Marked `AGENTS.md` + `CLAUDE.md` Binding

Ask for project goals, MVP boundaries, roles, target stack, and confirm the project-specific `figcraftDir`. Once approved, bind BOTH `AGENTS.md` and `CLAUDE.md` additively (existing content is preserved with `*.bak.<timestamp>`):

```powershell
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" install-agents-snippet `
  --project-dir "." `
  --project-code "SHADOW-CO" `
  --project-name "ShadowCompany" `
  --mcp-server-name "mini-kanban-shadow-co" `
  --figcraft-dir "designs/shadow-company"
```

Only the `<!-- BEGIN shadow-kanban --> ... <!-- END shadow-kanban -->` block is added or updated.

## Operational Recovery & Multi-Agent Edge Cases

### Key Rotation & Expiry (`rotate-project-key`)

Rotate an expired or compromised `mk_live_...` key **zero-downtime** without touching sibling `mini-kanban-*` entries:

```powershell
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" rotate-project-key `
  --kanban-dir "<hub-dir>" `
  --project-code "SHADOW-CO" `
  --mcp-config "<host-mcp-config>" `
  --revoke-previous-matching
```

Order enforced by the script: **(1)** create the new key, **(2)** back up (`*.bak.<timestamp>`) and update ONLY `mini-kanban-<slug>` in JSON/TOML, **(3)** revoke the old key(s) only after the config write succeeds. Plaintext keys and passwords are never echoed. Reload the MCP session once after rotating.

### Stale `hub.json` Recovery & Port Conflicts (`8080` / `5173`)

Run `kanban_bootstrap.py status --project-dir "."` and check:
- **`stalePath: true`:** the registered `kanbanRoot` directory was moved or renamed. Re-register additively without losing project records:
  ```powershell
  python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" register-hub --kanban-dir "<new-hub-path>"
  ```
- **`portConflictSuspected: true`:** the TCP port is occupied by another process (not Mini Kanban `/ready`). Stop the conflicting process or change the hub port and update `hub.json` with `register-hub --api-url "http://127.0.0.1:<port>"`.

### `docs/PROGRESS.md` Parallel-Branch Merge-Conflict Policy

- Do **not** regenerate `docs/PROGRESS.md` on every WIP commit across parallel feature branches (timestamps cause noisy merge conflicts).
- Refresh `export_progress_markdown` once at PR/integration time (or on the integration branch after merging). If a conflict occurs on `docs/PROGRESS.md`, merge code first and regenerate the snapshot from the hub rather than hand-merging stale lines.

### Multi-Subagent & Git Worktree Concurrency Discipline

- Multiple parallel workers sharing one project MCP key must pass a **distinct `agentLabel`** on `claim_and_get_task_capsule` and follow strict **1-ticket-per-worker WIP**.
- Always pass `expectedVersion` on `update_task_progress` and `propose_or_update_spec`. On a `409` lease/version conflict, stop, re-fetch the capsule, and never force-overwrite another worker's changes.
