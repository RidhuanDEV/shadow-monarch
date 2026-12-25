# Auto-Bootstrap Guide: Mini Kanban & FigCraft MCP

Use this playbook during **Step 0** of `/shadow-kanban` so new users do not have to discover repos or assemble configuration by hand. Always ask for confirmation before cloning repositories, building binaries, starting containers, or writing MCP config files (`L4_HIGH_IMPACT`).

## Security Rules (Non-Negotiable)

- **Never ask users to paste passwords into chat.** For fresh local installs, `kanban_bootstrap.py prepare-env` generates random secrets directly into gitignored `backend/.env`.
- **Never echo `.env` values or plaintext `mk_live_...` API keys.** `kanban_bootstrap.py provision-project` writes the key directly into the host MCP config (after backing up the existing file) and prints only `keyPrefix`.
- **Existing or remote Mini Kanban instances:** guide the user to log in via the Web UI (`http://localhost:5173` or their URL) and generate a revocable scoped API key directly.
- **No recursive deletes:** backups stay additive (`*.bak.<timestamp>`).

## Step 0 — Read-Only Environment Check (`L0`)

```powershell
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" status --project-dir "."
```

Inspect `apiReady`, `locator`, `agentsSnippetInstalled`, `toolchain`, and `mcpConfigs`.

## Step 0A — Mini Kanban (`https://github.com/RidhuanDEV/mini-kanban`)

If `apiReady` is `false` or `"mini-kanban"` is missing from the active host's MCP config, ask using the host's question tool:

1. **(Recommended)** Auto-setup Mini Kanban locally from `https://github.com/RidhuanDEV/mini-kanban` (clone, generate random local `.env`, start Postgres 18 Docker, migrate, seed, start API/UI, create project + scoped MCP key, register MCP with backup).
2. Connect to an already running Mini Kanban instance (user supplies the URL or creates a key in the Web UI).
3. `Other` — user prefers manual setup.

When option 1 is approved:

```powershell
git clone https://github.com/RidhuanDEV/mini-kanban.git "<kanban-dir>"
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" prepare-env --kanban-dir "<kanban-dir>" --project-dir "." --project-code "MK-APP"
docker compose -f "<kanban-dir>/backend/compose.yaml" up -d postgres
# Inside <kanban-dir>/backend (load DATABASE_URL from .env into process env without printing it):
go run ./cmd/migrate
go run ./cmd/seed
# Start API (<kanban-dir>/backend: go run ./cmd/api) and UI (<kanban-dir>/frontend: npm ci; npm run dev)
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" provision-project --kanban-dir "<kanban-dir>" --project-code "MK-APP" --project-name "App Name" --mcp-config "<host-mcp-config.json>"
```

## Step 0B — FigCraft MCP (`https://github.com/storytold/figcraft`)

If `figcraft` MCP is missing or disconnected, ask using the host's question tool:

1. **(Recommended)** Install `figcraft-cli` from `https://github.com/storytold/figcraft` (per [docs/mcp.md](https://github.com/storytold/figcraft/blob/main/docs/mcp.md)) and register `figcraft` in the host MCP config with backup.
2. Skip the UI mockup phase (backend/CLI project with no UI).
3. `Other` — user installs manually from `https://getartcraft.com/apps/figcraft`.

When option 1 is approved:

```powershell
git clone https://github.com/storytold/figcraft.git "<figcraft-dir>"
cargo build --release -p figcraft-cli   # inside <figcraft-dir> (or download official release binary)
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" register-figcraft-mcp --mcp-config "<host-mcp-config.json>" --figcraft-bin "<path-to-figcraft-cli>"
```

### Required One-Time User Notes

- **Reload MCP once:** most AI hosts (Antigravity, Claude Code/Desktop, Cursor, Codex) require reloading/restarting the MCP session once after editing MCP config JSON/TOML.
- **FigCraft GUI mode (optional):** if connecting to the desktop app rather than headless CLI mode, open *Preferences → Integrations → AI agents* in FigCraft once.

## Step 0C — Project Interview & Marked `AGENTS.md` Update

Ask the user for project goals, MVP boundaries, roles, target stack, and confirm adding the marked `shadow-kanban` block to `AGENTS.md`. Once approved:

```powershell
python "<skills>/shadow-kanban/scripts/kanban_bootstrap.py" install-agents-snippet --project-dir "."
```

Only the `<!-- BEGIN shadow-kanban --> ... <!-- END shadow-kanban -->` block is added or updated; existing text is preserved and backed up to `AGENTS.md.bak.<timestamp>`.
