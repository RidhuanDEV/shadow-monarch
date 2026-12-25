#!/usr/bin/env python3
"""Cross-platform additive bootstrap helper for Mini Kanban MCP and FigCraft MCP.

This helper never deletes files, never prints credentials or plaintext API keys,
never writes through symlinks/junctions, and refuses drive roots or placing
database backups inside the target Git repository.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import sys
from typing import Any
import urllib.error
import urllib.request

MINI_KANBAN_REPO = "https://github.com/RidhuanDEV/mini-kanban.git"
FIGCRAFT_REPO = "https://github.com/storytold/figcraft.git"
FIGCRAFT_DOCS_URL = "https://github.com/storytold/figcraft/blob/main/docs/mcp.md"
ARTCRAFT_SITE = "https://getartcraft.com/apps/figcraft"
DEFAULT_API_URL = "http://127.0.0.1:8080"
DEFAULT_AGENT_SCOPES = ["read:specs", "read:tasks", "agent:implement", "agent:architect"]
BEGIN_MARKER = "<!-- BEGIN shadow-kanban -->"
END_MARKER = "<!-- END shadow-kanban -->"
PROJECT_CODE_RE = re.compile(r"^[A-Z0-9-]{2,20}$")


def is_drive_root(path: Path) -> bool:
    resolved = path.resolve(strict=False)
    return resolved == resolved.parent


def is_inside(child: Path, parent: Path) -> bool:
    child_res = child.resolve(strict=False)
    parent_res = parent.resolve(strict=False)
    try:
        child_res.relative_to(parent_res)
        return True
    except ValueError:
        return False


def is_symlink_or_junction(path: Path) -> bool:
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(info.st_mode):
        return True
    file_attrs = getattr(info, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
    return bool(file_attrs & reparse_flag)


def ensure_safe_write_target(path: Path) -> None:
    if is_drive_root(path):
        raise ValueError(f"Refusing to write to drive root: {path}")
    if is_symlink_or_junction(path):
        raise ValueError(f"Refusing to write through symlink or junction: {path}")
    parent = path.parent
    current = parent
    while True:
        if is_symlink_or_junction(current):
            raise ValueError(f"Refusing to write through symlinked parent: {current}")
        if current == current.parent:
            break
        current = current.parent


def backup_file(path: Path) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    backup = path.with_name(f"{path.name}.bak.{stamp}")
    counter = 1
    while backup.exists():
        backup = path.with_name(f"{path.name}.bak.{stamp}.{counter}")
        counter += 1
    shutil.copy2(path, backup)
    return backup


def default_backup_dir() -> Path:
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "MiniKanban" / "backups" / "db"
    return Path.home() / ".local" / "share" / "mini-kanban" / "backups" / "db"


def read_env_map(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        clean_val = val.strip()
        if len(clean_val) >= 2 and clean_val[0] == clean_val[-1] and clean_val[0] in {"'", '"'}:
            clean_val = clean_val[1:-1]
        values[key.strip()] = clean_val
    return values


def probe_ready(api_url: str, timeout_s: float = 2.0) -> bool:
    url = api_url.rstrip("/") + "/ready"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            if resp.status != 200:
                return False
            data = json.loads(resp.read().decode("utf-8"))
            return bool(data.get("success") is True)
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return False


def detect_mcp_configs() -> dict[str, dict[str, Any]]:
    home = Path.home()
    candidates = {
        "antigravity": home / ".gemini" / "antigravity" / "mcp_config.json",
        "gemini": home / ".gemini" / "settings.json",
        "claude": home / ".claude.json",
        "codex": home / ".codex" / "config.toml",
    }
    found: dict[str, dict[str, Any]] = {}
    for host, path in candidates.items():
        if not path.is_file():
            found[host] = {"path": str(path), "exists": False, "miniKanban": False, "figcraft": False}
            continue
        has_mk = False
        has_fc = False
        try:
            text = path.read_text(encoding="utf-8")
            if path.suffix == ".json":
                parsed = json.loads(text)
                servers = parsed.get("mcpServers", {}) if isinstance(parsed, dict) else {}
                if isinstance(servers, dict):
                    has_mk = "mini-kanban" in servers
                    has_fc = "figcraft" in servers
            else:
                has_mk = bool(re.search(r"^\s*\[mcp_servers\.(?:mini-kanban|\"mini-kanban\")\]", text, re.M))
                has_fc = bool(re.search(r"^\s*\[mcp_servers\.(?:figcraft|\"figcraft\")\]", text, re.M))
        except (ValueError, OSError):
            pass
        found[host] = {"path": str(path), "exists": True, "miniKanban": has_mk, "figcraft": has_fc}
    return found


def resolve_figcraft_bin(explicit: str | None) -> Path | None:
    if explicit:
        candidate = Path(explicit).expanduser().resolve(strict=False)
        return candidate if candidate.is_file() else None
    in_path = shutil.which("figcraft-cli")
    if in_path:
        return Path(in_path)
    cargo_dir = Path.home() / ".cargo" / "bin"
    for name in ("figcraft-cli.exe", "figcraft-cli"):
        candidate = cargo_dir / name
        if candidate.is_file():
            return candidate
    return None


def cmd_status(args: argparse.Namespace) -> int:
    project_dir = Path(args.project_dir).resolve(strict=False)
    locator_path = project_dir / ".kanban-local.json"
    locator_info: dict[str, Any] = {"exists": False}
    if locator_path.is_file():
        try:
            raw = json.loads(locator_path.read_text(encoding="utf-8"))
            kanban_root = str(raw.get("kanbanRoot", ""))
            backup_raw = os.path.expandvars(str(raw.get("backupDir", "")))
            backup_path = Path(backup_raw).resolve(strict=False) if backup_raw else None
            locator_info = {
                "exists": True,
                "projectCode": raw.get("projectCode", ""),
                "kanbanRootExists": bool(kanban_root and Path(kanban_root).is_dir()),
                "backupDirOutsideProject": bool(backup_path and not is_inside(backup_path, project_dir)),
            }
        except (ValueError, OSError):
            locator_info = {"exists": True, "invalidJson": True}

    tools = {
        name: bool(shutil.which(name))
        for name in ("git", "docker", "go", "node", "npm", "cargo")
    }
    fc_bin = resolve_figcraft_bin(None)
    tools["figcraft-cli"] = fc_bin is not None

    agents_md = project_dir / "AGENTS.md"
    has_agents_block = False
    if agents_md.is_file():
        content = agents_md.read_text(encoding="utf-8", errors="replace")
        has_agents_block = BEGIN_MARKER in content and END_MARKER in content

    summary = {
        "apiUrl": args.api_url.rstrip("/"),
        "apiReady": probe_ready(args.api_url),
        "miniKanbanRepo": MINI_KANBAN_REPO,
        "figcraftRepo": FIGCRAFT_REPO,
        "figcraftDocs": FIGCRAFT_DOCS_URL,
        "artcraftSite": ARTCRAFT_SITE,
        "locator": locator_info,
        "agentsSnippetInstalled": has_agents_block,
        "toolchain": tools,
        "mcpConfigs": detect_mcp_configs(),
    }
    print(json.dumps(summary, indent=2))
    return 0


def set_env_keys(template: str, updates: dict[str, str]) -> str:
    remaining = dict(updates)
    lines: list[str] = []
    for line in template.splitlines():
        match = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
        if match and match.group(1) in remaining:
            key = match.group(1)
            lines.append(f"{key}={remaining.pop(key)}")
        else:
            lines.append(line)
    for key, val in remaining.items():
        lines.append(f"{key}={val}")
    return "\n".join(lines) + "\n"


def cmd_prepare_env(args: argparse.Namespace) -> int:
    kanban_dir = Path(args.kanban_dir).resolve(strict=False)
    project_dir = Path(args.project_dir).resolve(strict=False)
    if is_drive_root(kanban_dir) or is_drive_root(project_dir):
        raise ValueError("Refusing to operate on a drive root.")
    backup_dir = Path(os.path.expandvars(args.backup_dir)) if args.backup_dir else default_backup_dir()
    backup_dir = backup_dir.resolve(strict=False)
    if is_drive_root(backup_dir):
        raise ValueError(f"Refusing backupDir at drive root: {backup_dir}")
    if is_inside(backup_dir, project_dir):
        raise ValueError(f"Refusing backupDir inside project repository: {backup_dir}")

    project_code = args.project_code.strip().upper()
    if not PROJECT_CODE_RE.match(project_code):
        raise ValueError("project-code must match [A-Z0-9-]{2,20}")

    backend_env = kanban_dir / "backend" / ".env"
    backend_example = kanban_dir / "backend" / ".env.example"
    frontend_env = kanban_dir / "frontend" / ".env"
    frontend_example = kanban_dir / "frontend" / ".env.example"
    locator_path = project_dir / ".kanban-local.json"

    for target in (backend_env, frontend_env, locator_path):
        ensure_safe_write_target(target)

    actions: dict[str, str] = {}
    if backend_env.exists():
        actions["backendEnv"] = "kept"
    else:
        if not backend_example.is_file():
            raise FileNotFoundError(f"Missing template: {backend_example}")
        pg_pw = secrets.token_hex(16)
        updates = {
            "JWT_SECRET": secrets.token_urlsafe(36),
            "POSTGRES_USER": "backend",
            "POSTGRES_PASSWORD": pg_pw,
            "POSTGRES_DB": "mini_kanban",
            "DATABASE_URL": f"postgres://backend:{pg_pw}@localhost:5432/mini_kanban?sslmode=disable",
            "DATABASE_URL_DOCKER": f"postgresql://backend:{pg_pw}@postgres:5432/mini_kanban?sslmode=disable",
            "ADMIN_EMAIL": args.admin_email.strip().lower(),
            "ADMIN_PASSWORD": secrets.token_hex(16),
            "USER_PASSWORD": secrets.token_hex(16),
            "COMPOSE_PROJECT_NAME": "mini-kanban",
            "REFRESH_TOKEN_TRANSPORT": "cookie",
        }
        rendered = set_env_keys(backend_example.read_text(encoding="utf-8"), updates)
        if not args.dry_run:
            backend_env.parent.mkdir(parents=True, exist_ok=True)
            backend_env.write_text(rendered, encoding="utf-8")
        actions["backendEnv"] = "would-create" if args.dry_run else "created"

    if frontend_env.exists():
        actions["frontendEnv"] = "kept"
    else:
        if not frontend_example.is_file():
            raise FileNotFoundError(f"Missing template: {frontend_example}")
        if not args.dry_run:
            frontend_env.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(frontend_example, frontend_env)
        actions["frontendEnv"] = "would-create" if args.dry_run else "created"

    locator_data = {
        "kanbanRoot": str(kanban_dir),
        "backupDir": str(backup_dir),
        "projectCode": project_code,
        "progressFile": "docs/PROGRESS.md",
    }
    if locator_path.exists() and not args.update_locator:
        actions["locator"] = "kept"
    else:
        if not args.dry_run:
            project_dir.mkdir(parents=True, exist_ok=True)
            if locator_path.exists():
                backup_file(locator_path)
            locator_path.write_text(json.dumps(locator_data, indent=2) + "\n", encoding="utf-8")
        actions["locator"] = (
            "would-write" if args.dry_run else ("updated" if locator_path.exists() and args.update_locator else "created")
        )

    gitignore = project_dir / ".gitignore"
    locator_ignored = False
    if gitignore.is_file():
        for line in gitignore.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.strip() == ".kanban-local.json":
                locator_ignored = True
                break

    print(
        json.dumps(
            {
                "dryRun": bool(args.dry_run),
                "kanbanDir": str(kanban_dir),
                "projectDir": str(project_dir),
                "backupDir": str(backup_dir),
                "projectCode": project_code,
                "locatorGitignored": locator_ignored,
                "actions": actions,
            },
            indent=2,
        )
    )
    return 0


def http_json(method: str, url: str, body: dict[str, Any] | None = None, token: str | None = None) -> dict[str, Any]:
    headers = {"Accept": "application/json"}
    data_bytes = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data_bytes = json.dumps(body).encode("utf-8")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def update_mcp_json(path: Path, server_name: str, entry: dict[str, Any], force: bool = True) -> dict[str, Any]:
    ensure_safe_write_target(path)
    existing: dict[str, Any] = {}
    backup_path: str | None = None
    if path.is_file():
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ValueError(f"MCP config root must be a JSON object: {path}")
        existing = loaded
    servers = existing.get("mcpServers")
    if servers is None:
        servers = {}
        existing["mcpServers"] = servers
    if not isinstance(servers, dict):
        raise ValueError(f"mcpServers must be a JSON object: {path}")
    if server_name in servers and not force:
        return {"status": "kept", "mcpConfigPath": str(path), "backupPath": None}
    if path.is_file():
        backup_path = str(backup_file(path))
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
    servers[server_name] = entry
    path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
    return {"status": "updated" if backup_path else "created", "mcpConfigPath": str(path), "backupPath": backup_path}


def cmd_provision_project(args: argparse.Namespace) -> int:
    kanban_dir = Path(args.kanban_dir).resolve(strict=False)
    env_file = kanban_dir / "backend" / ".env"
    env_map = read_env_map(env_file)
    email = env_map.get("ADMIN_EMAIL", "")
    password = env_map.get("ADMIN_PASSWORD", "")
    if not email or not password:
        raise ValueError(f"ADMIN_EMAIL or ADMIN_PASSWORD missing in {env_file}")

    project_code = args.project_code.strip().upper()
    if not PROJECT_CODE_RE.match(project_code):
        raise ValueError("project-code must match [A-Z0-9-]{2,20}")

    api_url = args.api_url.rstrip("/")
    if args.dry_run:
        print(
            json.dumps(
                {
                    "dryRun": True,
                    "apiUrl": api_url,
                    "projectCode": project_code,
                    "scopes": DEFAULT_AGENT_SCOPES,
                    "mcpConfigPath": str(args.mcp_config) if args.mcp_config else None,
                },
                indent=2,
            )
        )
        return 0

    login = http_json("POST", f"{api_url}/api/auth/login", {"email": email, "password": password})
    token = str(login.get("data", {}).get("token", ""))
    if not token:
        raise RuntimeError("Login succeeded without access token.")

    listed = http_json("GET", f"{api_url}/api/projects", token=token)
    project_id = ""
    for item in listed.get("data", []):
        if isinstance(item, dict) and str(item.get("code", "")).upper() == project_code:
            project_id = str(item.get("id", ""))
            break
    created_project = False
    if not project_id:
        created = http_json(
            "POST",
            f"{api_url}/api/projects",
            {"code": project_code, "name": args.project_name.strip(), "wipLimit": 3},
            token=token,
        )
        project_id = str(created.get("data", {}).get("id", ""))
        created_project = True
    if not project_id:
        raise RuntimeError("Failed to resolve or create project.")

    key_resp = http_json(
        "POST",
        f"{api_url}/api/projects/{project_id}/api-keys",
        {"name": args.key_name.strip(), "scopes": DEFAULT_AGENT_SCOPES, "expiresInDays": 90},
        token=token,
    )
    key_data = key_resp.get("data", {})
    key_prefix = str(key_data.get("key", {}).get("keyPrefix", ""))
    plaintext = str(key_data.get("plaintextKey", ""))
    if not key_prefix or not plaintext:
        raise RuntimeError("API key creation response missing expected fields.")

    mcp_result: dict[str, Any] = {"status": "skipped", "mcpConfigPath": None, "backupPath": None}
    if args.mcp_config:
        mcp_path = Path(args.mcp_config).expanduser().resolve(strict=False)
        entry = {
            "serverUrl": f"{api_url}/api/mcp",
            "headers": {"Authorization": f"Bearer {plaintext}"},
        }
        mcp_result = update_mcp_json(mcp_path, "mini-kanban", entry, force=True)

    # Never emit plaintext API key or password to stdout/stderr.
    print(
        json.dumps(
            {
                "projectId": project_id,
                "projectCode": project_code,
                "projectCreated": created_project,
                "keyPrefix": key_prefix,
                "scopes": DEFAULT_AGENT_SCOPES,
                "mcpConfig": mcp_result,
                "reloadRequired": bool(args.mcp_config),
            },
            indent=2,
        )
    )
    return 0


def cmd_register_figcraft(args: argparse.Namespace) -> int:
    fc_bin = resolve_figcraft_bin(args.figcraft_bin)
    if fc_bin is None:
        raise FileNotFoundError(
            f"figcraft-cli not found. Install from {FIGCRAFT_REPO} (docs: {FIGCRAFT_DOCS_URL})."
        )
    mcp_path = Path(args.mcp_config).expanduser().resolve(strict=False)
    ensure_safe_write_target(mcp_path)
    entry = {"command": str(fc_bin), "args": ["mcp"]}
    if args.dry_run:
        print(
            json.dumps(
                {
                    "dryRun": True,
                    "mcpConfigPath": str(mcp_path),
                    "server": "figcraft",
                    "command": entry["command"],
                    "args": entry["args"],
                },
                indent=2,
            )
        )
        return 0
    result = update_mcp_json(mcp_path, "figcraft", entry, force=bool(args.force))
    result["reloadRequired"] = result["status"] in {"created", "updated"}
    result["command"] = str(fc_bin)
    print(json.dumps(result, indent=2))
    return 0


def extract_agents_snippet() -> str:
    snippet_file = Path(__file__).resolve().parents[1] / "references" / "AGENTS-SNIPPET.md"
    raw = snippet_file.read_text(encoding="utf-8")
    match = re.search(r"```markdown\r?\n(.*?)\r?\n```", raw, re.S)
    if not match:
        raise RuntimeError(f"Could not locate markdown code block in {snippet_file}")
    return match.group(1).strip()


def cmd_install_agents_snippet(args: argparse.Namespace) -> int:
    project_dir = Path(args.project_dir).resolve(strict=False)
    if is_drive_root(project_dir):
        raise ValueError("Refusing to write AGENTS.md at a drive root.")
    agents_path = project_dir / "AGENTS.md"
    ensure_safe_write_target(agents_path)
    body = extract_agents_snippet()
    block = f"{BEGIN_MARKER}\n{body}\n{END_MARKER}"
    pattern = re.compile(re.escape(BEGIN_MARKER) + r"[\s\S]*?" + re.escape(END_MARKER))

    backup_path: str | None = None
    if agents_path.is_file():
        current = agents_path.read_text(encoding="utf-8")
        if pattern.search(current):
            updated = pattern.sub(lambda _m: block, current)
            status = "unchanged" if updated == current else "updated"
        else:
            updated = current.rstrip() + "\n\n" + block + "\n"
            status = "appended"
        if status != "unchanged" and not args.dry_run:
            backup_path = str(backup_file(agents_path))
            agents_path.write_text(updated, encoding="utf-8")
    else:
        status = "created"
        if not args.dry_run:
            project_dir.mkdir(parents=True, exist_ok=True)
            agents_path.write_text(block + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "dryRun": bool(args.dry_run),
                "agentsPath": str(agents_path),
                "status": f"would-{status}" if args.dry_run and status != "unchanged" else status,
                "backupPath": backup_path,
            },
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Safe additive bootstrap helper for Mini Kanban MCP and FigCraft MCP."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Read-only environment, toolchain, and MCP config check.")
    p_status.add_argument("--project-dir", default=".")
    p_status.add_argument("--api-url", default=DEFAULT_API_URL)
    p_status.set_defaults(func=cmd_status)

    p_env = sub.add_parser("prepare-env", help="Create local .env files and external backup locator.")
    p_env.add_argument("--kanban-dir", required=True)
    p_env.add_argument("--project-dir", required=True)
    p_env.add_argument("--backup-dir", default="")
    p_env.add_argument("--project-code", default="MK-APP")
    p_env.add_argument("--admin-email", default="admin@example.com")
    p_env.add_argument("--update-locator", action="store_true")
    p_env.add_argument("--dry-run", action="store_true")
    p_env.set_defaults(func=cmd_prepare_env)

    p_prov = sub.add_parser("provision-project", help="Create project and scoped MCP API key without echoing secrets.")
    p_prov.add_argument("--kanban-dir", required=True)
    p_prov.add_argument("--project-code", required=True)
    p_prov.add_argument("--project-name", required=True)
    p_prov.add_argument("--api-url", default=DEFAULT_API_URL)
    p_prov.add_argument("--key-name", default="agent-mcp")
    p_prov.add_argument("--mcp-config", default="")
    p_prov.add_argument("--dry-run", action="store_true")
    p_prov.set_defaults(func=cmd_provision_project)

    p_fc = sub.add_parser("register-figcraft-mcp", help="Register figcraft-cli mcp in a JSON MCP config file.")
    p_fc.add_argument("--mcp-config", required=True)
    p_fc.add_argument("--figcraft-bin", default="")
    p_fc.add_argument("--force", action="store_true")
    p_fc.add_argument("--dry-run", action="store_true")
    p_fc.set_defaults(func=cmd_register_figcraft)

    p_ag = sub.add_parser("install-agents-snippet", help="Additively update marked shadow-kanban block in AGENTS.md.")
    p_ag.add_argument("--project-dir", required=True)
    p_ag.add_argument("--dry-run", action="store_true")
    p_ag.set_defaults(func=cmd_install_agents_snippet)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
