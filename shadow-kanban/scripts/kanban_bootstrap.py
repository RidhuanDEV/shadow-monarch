#!/usr/bin/env python3
"""Cross-platform additive bootstrap helper for a single shared Mini Kanban MCP hub and FigCraft MCP.

Supports multi-project isolation against one shared Mini Kanban server and database:
- Stores the shared hub location in %LOCALAPPDATA%\\MiniKanban\\hub.json (or ~/.config/mini-kanban/hub.json).
- Registers isolated per-project MCP server names (mini-kanban-<slug>) in JSON or TOML host configs
  so adding a second project never overwrites the first project's API key.
- Synchronizes marked shadow-kanban blocks additively into both AGENTS.md and CLAUDE.md,
  binding each repository strictly to its own projectCode, MCP server name, and figcraftDir.
- Never deletes files, never prints credentials or plaintext API keys, never writes through
  symlinks/junctions, and refuses drive roots or placing database backups inside a target Git repo.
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
import socket
import stat
import sys
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

MINI_KANBAN_REPO = "https://github.com/RidhuanDEV/mini-kanban.git"
FIGCRAFT_REPO = "https://github.com/storytold/figcraft.git"
FIGCRAFT_DOCS_URL = "https://github.com/storytold/figcraft/blob/main/docs/mcp.md"
ARTCRAFT_SITE = "https://getartcraft.com/apps/figcraft"
DEFAULT_API_URL = "http://127.0.0.1:8080"
DEFAULT_UI_URL = "http://127.0.0.1:5173"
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
    current = path.parent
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


def default_hub_registry_path(explicit: str | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve(strict=False)
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "MiniKanban" / "hub.json"
    return Path.home() / ".config" / "mini-kanban" / "hub.json"


def slugify_server_name(project_code: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", project_code.strip().lower()).strip("-")
    if not slug:
        raise ValueError(f"Cannot derive MCP server slug from project code: {project_code!r}")
    return f"mini-kanban-{slug}"


def validate_figcraft_dir(raw: str) -> str:
    clean = raw.strip()
    if not clean:
        return ""
    if len(clean) > 300 or "\x00" in clean:
        raise ValueError("figcraft-dir must be <= 300 chars and free of NUL bytes")
    for seg in clean.replace("\\", "/").split("/"):
        if seg == "..":
            raise ValueError("figcraft-dir must not contain path traversal (..)")
    return clean


def read_hub_registry(registry_path: Path) -> dict[str, Any]:
    if not registry_path.is_file():
        return {"registered": False, "path": str(registry_path)}
    try:
        raw = json.loads(registry_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {"registered": False, "path": str(registry_path), "invalidJson": True}
        kanban_root = str(raw.get("kanbanRoot", ""))
        return {
            "registered": True,
            "path": str(registry_path),
            "kanbanRoot": kanban_root,
            "kanbanRootExists": bool(kanban_root and Path(kanban_root).is_dir()),
            "apiUrl": str(raw.get("apiUrl", DEFAULT_API_URL)).rstrip("/"),
            "uiUrl": str(raw.get("uiUrl", DEFAULT_UI_URL)).rstrip("/"),
            "backupDir": str(raw.get("backupDir", "")),
            "projects": raw.get("projects", {}) if isinstance(raw.get("projects"), dict) else {},
        }
    except (ValueError, OSError):
        return {"registered": False, "path": str(registry_path), "invalidJson": True}


def save_hub_registry(
    registry_path: Path,
    kanban_root: Path,
    api_url: str,
    ui_url: str,
    backup_dir: Path | None = None,
    project_binding: dict[str, Any] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    ensure_safe_write_target(registry_path)
    existing = read_hub_registry(registry_path)
    projects = dict(existing.get("projects", {})) if isinstance(existing.get("projects"), dict) else {}
    if project_binding and project_binding.get("projectCode"):
        projects[str(project_binding["projectCode"]).upper()] = project_binding
    payload: dict[str, Any] = {
        "kanbanRoot": str(kanban_root.resolve(strict=False)),
        "apiUrl": api_url.rstrip("/"),
        "uiUrl": ui_url.rstrip("/"),
        "backupDir": str(backup_dir.resolve(strict=False)) if backup_dir else str(existing.get("backupDir", default_backup_dir())),
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "projects": projects,
    }
    backup_path: str | None = None
    if not dry_run:
        registry_path.parent.mkdir(parents=True, exist_ok=True)
        if registry_path.is_file():
            backup_path = str(backup_file(registry_path))
        registry_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {
        "path": str(registry_path),
        "status": "would-write" if dry_run else ("updated" if backup_path else "created"),
        "backupPath": backup_path,
        "kanbanRoot": payload["kanbanRoot"],
        "apiUrl": payload["apiUrl"],
        "uiUrl": payload["uiUrl"],
        "projectCount": len(projects),
    }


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


def probe_tcp_port(api_url: str, timeout_s: float = 1.0) -> bool:
    parsed = urllib.parse.urlparse(api_url)
    host = parsed.hostname
    if not host:
        return False
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        with socket.create_connection((host, port), timeout=timeout_s):
            return True
    except OSError:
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
            found[host] = {
                "path": str(path),
                "exists": False,
                "miniKanban": False,
                "miniKanbanServers": [],
                "figcraft": False,
            }
            continue
        mk_servers: list[str] = []
        has_fc = False
        try:
            text = path.read_text(encoding="utf-8")
            if path.suffix == ".json":
                parsed = json.loads(text)
                servers = parsed.get("mcpServers", {}) if isinstance(parsed, dict) else {}
                if isinstance(servers, dict):
                    mk_servers = sorted(
                        name for name in servers if name == "mini-kanban" or name.startswith("mini-kanban-")
                    )
                    has_fc = "figcraft" in servers
            else:
                for match in re.finditer(r"^\s*\[mcp_servers\.(?:\"([^\"]+)\"|([A-Za-z0-9_-]+))\]", text, re.M):
                    name = match.group(1) or match.group(2) or ""
                    if name == "mini-kanban" or name.startswith("mini-kanban-"):
                        mk_servers.append(name)
                    if name == "figcraft":
                        has_fc = True
                mk_servers = sorted(set(mk_servers))
        except (ValueError, OSError):
            pass
        found[host] = {
            "path": str(path),
            "exists": True,
            "miniKanban": bool(mk_servers),
            "miniKanbanServers": mk_servers,
            "figcraft": has_fc,
        }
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


def cmd_register_hub(args: argparse.Namespace) -> int:
    kanban_dir = Path(args.kanban_dir).resolve(strict=False)
    if is_drive_root(kanban_dir):
        raise ValueError("Refusing to register a drive root as Mini Kanban hub.")
    if not (kanban_dir / "backend" / "go.mod").is_file():
        raise ValueError(f"Expected backend/go.mod inside Mini Kanban hub: {kanban_dir}")
    registry_path = default_hub_registry_path(args.hub_registry)
    backup_dir = Path(os.path.expandvars(args.backup_dir)) if args.backup_dir else default_backup_dir()
    if is_drive_root(backup_dir):
        raise ValueError(f"Refusing backupDir at drive root: {backup_dir}")
    res = save_hub_registry(
        registry_path=registry_path,
        kanban_root=kanban_dir,
        api_url=args.api_url,
        ui_url=args.ui_url,
        backup_dir=backup_dir,
        dry_run=bool(args.dry_run),
    )
    print(json.dumps({"dryRun": bool(args.dry_run), "hub": res}, indent=2))
    return 0


def _has_marker_block(path: Path) -> bool:
    if not path.is_file():
        return False
    content = path.read_text(encoding="utf-8", errors="replace")
    return BEGIN_MARKER in content and END_MARKER in content


def cmd_status(args: argparse.Namespace) -> int:
    project_dir = Path(args.project_dir).resolve(strict=False)
    registry_path = default_hub_registry_path(args.hub_registry)
    hub_info = read_hub_registry(registry_path)

    locator_path = project_dir / ".kanban-local.json"
    locator_info: dict[str, Any] = {"exists": False}
    bound_code = ""
    bound_server = ""
    bound_figcraft = ""
    if locator_path.is_file():
        try:
            raw = json.loads(locator_path.read_text(encoding="utf-8"))
            kanban_root = str(raw.get("kanbanRoot", ""))
            backup_raw = os.path.expandvars(str(raw.get("backupDir", "")))
            backup_path = Path(backup_raw).resolve(strict=False) if backup_raw else None
            bound_code = str(raw.get("projectCode", ""))
            bound_server = str(raw.get("mcpServerName", slugify_server_name(bound_code) if bound_code else ""))
            bound_figcraft = str(raw.get("figcraftDir", ""))
            locator_info = {
                "exists": True,
                "projectCode": bound_code,
                "mcpServerName": bound_server,
                "figcraftDir": bound_figcraft,
                "kanbanRootExists": bool(kanban_root and Path(kanban_root).is_dir()),
                "backupDirOutsideProject": bool(backup_path and not is_inside(backup_path, project_dir)),
            }
        except (ValueError, OSError):
            locator_info = {"exists": True, "invalidJson": True}

    api_url = args.api_url.rstrip("/")
    if api_url == DEFAULT_API_URL and hub_info.get("registered") and hub_info.get("apiUrl"):
        api_url = str(hub_info["apiUrl"]).rstrip("/")
    api_ready = probe_ready(api_url)
    tcp_port_open = True if api_ready else probe_tcp_port(api_url)
    port_conflict_suspected = bool(tcp_port_open and not api_ready)
    stale_path = bool(hub_info.get("registered") and not hub_info.get("kanbanRootExists"))
    recovery_hint = ""
    if stale_path:
        recovery_hint = (
            'Registered hub path no longer exists. Re-register with: '
            'kanban_bootstrap.py register-hub --kanban-dir "<new-path>"'
        )
    elif port_conflict_suspected:
        recovery_hint = (
            f"TCP port for {api_url} is occupied by a non-Mini-Kanban process. "
            "Stop the conflicting process or change the hub port and update hub.json via register-hub --api-url."
        )

    tools = {name: bool(shutil.which(name)) for name in ("git", "docker", "go", "node", "npm", "cargo")}
    tools["figcraft-cli"] = resolve_figcraft_bin(None) is not None

    agents_synced = _has_marker_block(project_dir / "AGENTS.md")
    claude_synced = _has_marker_block(project_dir / "CLAUDE.md")
    hub_exists = bool(hub_info.get("kanbanRootExists")) or bool(locator_info.get("kanbanRootExists"))

    summary = {
        "apiUrl": api_url,
        "apiReady": api_ready,
        "tcpPortOpen": tcp_port_open,
        "portConflictSuspected": port_conflict_suspected,
        "stalePath": stale_path,
        "recoveryHint": recovery_hint,
        "hub": {
            **hub_info,
            "apiReady": api_ready,
            "tcpPortOpen": tcp_port_open,
            "portConflictSuspected": port_conflict_suspected,
            "stalePath": stale_path,
            "neverSuggestDuplicateClone": hub_exists,
        },
        "projectBinding": {
            "projectCode": bound_code,
            "mcpServerName": bound_server,
            "figcraftDir": bound_figcraft,
            "agentsMdSynced": agents_synced,
            "claudeMdSynced": claude_synced,
        },
        "miniKanbanRepo": MINI_KANBAN_REPO,
        "figcraftRepo": FIGCRAFT_REPO,
        "figcraftDocs": FIGCRAFT_DOCS_URL,
        "artcraftSite": ARTCRAFT_SITE,
        "locator": locator_info,
        "agentsSnippetInstalled": agents_synced,
        "claudeSnippetInstalled": claude_synced,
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
    figcraft_dir = validate_figcraft_dir(args.figcraft_dir)
    server_name = args.server_name.strip() if args.server_name else slugify_server_name(project_code)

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
        "mcpServerName": server_name,
        "figcraftDir": figcraft_dir,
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

    hub_registry = save_hub_registry(
        registry_path=default_hub_registry_path(args.hub_registry),
        kanban_root=kanban_dir,
        api_url=args.api_url,
        ui_url=args.ui_url,
        backup_dir=backup_dir,
        dry_run=bool(args.dry_run),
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
                "mcpServerName": server_name,
                "figcraftDir": figcraft_dir,
                "locatorGitignored": locator_ignored,
                "hubRegistry": hub_registry,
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
        raw = resp.read().decode("utf-8").strip()
        return json.loads(raw) if raw else {}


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
        return {"status": "kept", "serverName": server_name, "mcpConfigPath": str(path), "backupPath": None}
    if path.is_file():
        backup_path = str(backup_file(path))
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
    servers[server_name] = entry
    path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
    return {
        "status": "updated" if backup_path else "created",
        "serverName": server_name,
        "mcpConfigPath": str(path),
        "backupPath": backup_path,
    }


def _toml_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def update_mcp_toml(path: Path, server_name: str, url: str, bearer_token: str, force: bool = True) -> dict[str, Any]:
    ensure_safe_write_target(path)
    header_key = f'mcp_servers."{server_name}"' if "-" in server_name else f"mcp_servers.{server_name}"
    block = (
        f"[{header_key}]\n"
        f'url = "{_toml_escape(url)}"\n'
        f"http_headers = {{ Authorization = \"Bearer {_toml_escape(bearer_token)}\" }}\n"
    )
    section_re = re.compile(
        rf"(?ms)^\[mcp_servers\.(?:\"{re.escape(server_name)}\"|{re.escape(server_name)})\][^\n]*\n.*?(?=^\[|\Z)"
    )
    backup_path: str | None = None
    if path.is_file():
        text = path.read_text(encoding="utf-8")
        if section_re.search(text):
            if not force:
                return {"status": "kept", "serverName": server_name, "mcpConfigPath": str(path), "backupPath": None}
            updated = section_re.sub(lambda _m: block + "\n", text)
            status = "updated"
        else:
            updated = text.rstrip() + ("\n\n" if text.strip() else "") + block
            status = "updated"
        backup_path = str(backup_file(path))
        path.write_text(updated, encoding="utf-8")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(block, encoding="utf-8")
        status = "created"
    return {
        "status": status,
        "serverName": server_name,
        "mcpConfigPath": str(path),
        "backupPath": backup_path,
    }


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

    server_name = args.server_name.strip() if args.server_name else slugify_server_name(project_code)
    figcraft_dir = validate_figcraft_dir(args.figcraft_dir)
    api_url = args.api_url.rstrip("/")

    settings_payload: dict[str, Any] = {}
    if figcraft_dir:
        settings_payload["figcraftDir"] = figcraft_dir
    if args.repo_url.strip():
        settings_payload["repoUrl"] = args.repo_url.strip()
    if args.require_figcraft_on_ui is not None:
        settings_payload["requireFigcraftOnUi"] = args.require_figcraft_on_ui.lower() == "true"
    if args.default_dod:
        settings_payload["defaultDodTemplate"] = [item.strip() for item in args.default_dod if item.strip()]

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dryRun": True,
                    "apiUrl": api_url,
                    "projectCode": project_code,
                    "mcpServerName": server_name,
                    "settings": settings_payload,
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
        create_body: dict[str, Any] = {
            "code": project_code,
            "name": args.project_name.strip(),
            "wipLimit": args.wip_limit,
            **settings_payload,
        }
        created = http_json("POST", f"{api_url}/api/projects", create_body, token=token)
        project_id = str(created.get("data", {}).get("id", ""))
        created_project = True
    elif settings_payload:
        http_json("PATCH", f"{api_url}/api/projects/{project_id}", settings_payload, token=token)
    if not project_id:
        raise RuntimeError("Failed to resolve or create project.")

    key_name = args.key_name.strip() if args.key_name.strip() else server_name
    key_resp = http_json(
        "POST",
        f"{api_url}/api/projects/{project_id}/api-keys",
        {"name": key_name, "scopes": DEFAULT_AGENT_SCOPES, "expiresInDays": 90},
        token=token,
    )
    key_data = key_resp.get("data", {})
    key_prefix = str(key_data.get("key", {}).get("keyPrefix", ""))
    plaintext = str(key_data.get("plaintextKey", ""))
    if not key_prefix or not plaintext:
        raise RuntimeError("API key creation response missing expected fields.")

    mcp_result: dict[str, Any] = {"status": "skipped", "serverName": server_name, "mcpConfigPath": None, "backupPath": None}
    if args.mcp_config:
        mcp_path = Path(args.mcp_config).expanduser().resolve(strict=False)
        if mcp_path.suffix.lower() == ".toml":
            mcp_result = update_mcp_toml(mcp_path, server_name, f"{api_url}/api/mcp", plaintext, force=True)
        else:
            entry = {
                "serverUrl": f"{api_url}/api/mcp",
                "headers": {"Authorization": f"Bearer {plaintext}"},
            }
            mcp_result = update_mcp_json(mcp_path, server_name, entry, force=True)

    locator_status = "skipped"
    if args.project_dir:
        project_dir = Path(args.project_dir).resolve(strict=False)
        locator_path = project_dir / ".kanban-local.json"
        ensure_safe_write_target(locator_path)
        existing_loc: dict[str, Any] = {}
        if locator_path.is_file():
            existing_loc = json.loads(locator_path.read_text(encoding="utf-8"))
            backup_file(locator_path)
            locator_status = "updated"
        else:
            project_dir.mkdir(parents=True, exist_ok=True)
            locator_status = "created"
        existing_loc.update(
            {
                "kanbanRoot": str(kanban_dir),
                "backupDir": str(existing_loc.get("backupDir", default_backup_dir())),
                "projectCode": project_code,
                "mcpServerName": server_name,
                "figcraftDir": figcraft_dir or str(existing_loc.get("figcraftDir", "")),
                "progressFile": str(existing_loc.get("progressFile", "docs/PROGRESS.md")),
            }
        )
        locator_path.write_text(json.dumps(existing_loc, indent=2) + "\n", encoding="utf-8")

    hub_registry = save_hub_registry(
        registry_path=default_hub_registry_path(args.hub_registry),
        kanban_root=kanban_dir,
        api_url=api_url,
        ui_url=args.ui_url,
        project_binding={
            "projectCode": project_code,
            "projectId": project_id,
            "mcpServerName": server_name,
            "figcraftDir": figcraft_dir,
            "projectDir": str(Path(args.project_dir).resolve(strict=False)) if args.project_dir else "",
        },
    )

    # Never emit plaintext API key or password to stdout/stderr.
    print(
        json.dumps(
            {
                "projectId": project_id,
                "projectCode": project_code,
                "projectCreated": created_project,
                "mcpServerName": server_name,
                "figcraftDir": figcraft_dir,
                "keyPrefix": key_prefix,
                "scopes": DEFAULT_AGENT_SCOPES,
                "locatorStatus": locator_status,
                "hubRegistry": hub_registry,
                "mcpConfig": mcp_result,
                "reloadRequired": bool(args.mcp_config),
            },
            indent=2,
        )
    )
    return 0


def cmd_rotate_project_key(args: argparse.Namespace) -> int:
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

    server_name = args.server_name.strip() if args.server_name else slugify_server_name(project_code)
    key_name = args.key_name.strip() if args.key_name else server_name
    api_url = args.api_url.rstrip("/")

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dryRun": True,
                    "apiUrl": api_url,
                    "projectCode": project_code,
                    "mcpServerName": server_name,
                    "keyName": key_name,
                    "expiresInDays": args.expires_in_days,
                    "revokeOldKeyId": args.revoke_old_key_id or None,
                    "revokePreviousMatching": bool(args.revoke_previous_matching),
                    "mcpConfigPath": str(args.mcp_config) if args.mcp_config else None,
                    "zeroDowntimeOrder": [
                        "create-new-key",
                        "backup-and-update-mcp-config",
                        "revoke-old-key",
                    ],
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
    if not project_id:
        raise RuntimeError(f"Project not found in shared hub: {project_code}")

    old_key_ids: list[str] = []
    if args.revoke_old_key_id.strip():
        old_key_ids.append(args.revoke_old_key_id.strip())
    if args.revoke_previous_matching:
        workbench = http_json("GET", f"{api_url}/api/projects/{project_id}/workbench", token=token)
        api_keys = workbench.get("data", {}).get("apiKeys", [])
        if isinstance(api_keys, list):
            for entry in api_keys:
                if (
                    isinstance(entry, dict)
                    and entry.get("name") == key_name
                    and not entry.get("revokedAt")
                    and entry.get("id")
                ):
                    kid = str(entry["id"])
                    if kid not in old_key_ids:
                        old_key_ids.append(kid)

    # 1. Create new key first (zero-downtime rotation).
    key_resp = http_json(
        "POST",
        f"{api_url}/api/projects/{project_id}/api-keys",
        {"name": key_name, "scopes": DEFAULT_AGENT_SCOPES, "expiresInDays": args.expires_in_days},
        token=token,
    )
    key_data = key_resp.get("data", {})
    new_key_obj = key_data.get("key", {}) if isinstance(key_data.get("key"), dict) else {}
    new_key_id = str(new_key_obj.get("id", ""))
    new_key_prefix = str(new_key_obj.get("keyPrefix", ""))
    plaintext = str(key_data.get("plaintextKey", ""))
    if not new_key_prefix or not plaintext:
        raise RuntimeError("API key rotation response missing expected fields.")

    # 2. Backup and update ONLY this project's MCP config entry before revoking old keys.
    mcp_result: dict[str, Any] = {"status": "skipped", "serverName": server_name, "mcpConfigPath": None, "backupPath": None}
    if args.mcp_config:
        mcp_path = Path(args.mcp_config).expanduser().resolve(strict=False)
        if mcp_path.suffix.lower() == ".toml":
            mcp_result = update_mcp_toml(mcp_path, server_name, f"{api_url}/api/mcp", plaintext, force=True)
        else:
            entry = {
                "serverUrl": f"{api_url}/api/mcp",
                "headers": {"Authorization": f"Bearer {plaintext}"},
            }
            mcp_result = update_mcp_json(mcp_path, server_name, entry, force=True)

    # 3. Only after MCP config write succeeded, revoke old key(s) (never revoking the new key).
    revoked_ids: list[str] = []
    for old_id in old_key_ids:
        if old_id and old_id != new_key_id:
            http_json("DELETE", f"{api_url}/api/projects/{project_id}/api-keys/{old_id}", token=token)
            revoked_ids.append(old_id)

    # Never emit plaintext API key or password to stdout/stderr.
    print(
        json.dumps(
            {
                "projectId": project_id,
                "projectCode": project_code,
                "mcpServerName": server_name,
                "newKeyPrefix": new_key_prefix,
                "revokedKeyIds": revoked_ids,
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


def render_agents_snippet(
    project_code: str,
    project_name: str,
    mcp_server_name: str,
    figcraft_dir: str,
    progress_file: str,
) -> str:
    snippet_file = Path(__file__).resolve().parents[1] / "references" / "AGENTS-SNIPPET.md"
    raw = snippet_file.read_text(encoding="utf-8")
    match = re.search(r"```markdown\r?\n(.*?)\r?\n```", raw, re.S)
    if not match:
        raise RuntimeError(f"Could not locate markdown code block in {snippet_file}")
    body = match.group(1).strip()
    replacements = {
        "{{PROJECT_CODE}}": project_code or "<PROJECT_CODE>",
        "{{PROJECT_NAME}}": project_name or project_code or "<PROJECT_NAME>",
        "{{MCP_SERVER_NAME}}": mcp_server_name or "mini-kanban",
        "{{FIGCRAFT_DIR}}": figcraft_dir or "./designs",
        "{{PROGRESS_FILE}}": progress_file or "docs/PROGRESS.md",
    }
    for token, value in replacements.items():
        body = body.replace(token, value)
    return body


def _write_marked_block(target_path: Path, block: str, dry_run: bool) -> dict[str, Any]:
    ensure_safe_write_target(target_path)
    pattern = re.compile(re.escape(BEGIN_MARKER) + r"[\s\S]*?" + re.escape(END_MARKER))
    backup_path: str | None = None
    if target_path.is_file():
        current = target_path.read_text(encoding="utf-8")
        if pattern.search(current):
            updated = pattern.sub(lambda _m: block, current)
            status = "unchanged" if updated == current else "updated"
        else:
            updated = current.rstrip() + "\n\n" + block + "\n"
            status = "appended"
        if status != "unchanged" and not dry_run:
            backup_path = str(backup_file(target_path))
            target_path.write_text(updated, encoding="utf-8")
    else:
        status = "created"
        if not dry_run:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(block + "\n", encoding="utf-8")
    return {
        "path": str(target_path),
        "status": f"would-{status}" if dry_run and status != "unchanged" else status,
        "backupPath": backup_path,
    }


def cmd_install_agents_snippet(args: argparse.Namespace) -> int:
    project_dir = Path(args.project_dir).resolve(strict=False)
    if is_drive_root(project_dir):
        raise ValueError("Refusing to write AGENTS.md at a drive root.")
    project_code = args.project_code.strip().upper()
    server_name = args.mcp_server_name.strip() or (slugify_server_name(project_code) if project_code else "mini-kanban")
    figcraft_dir = validate_figcraft_dir(args.figcraft_dir) if args.figcraft_dir else "./designs"
    body = render_agents_snippet(
        project_code=project_code,
        project_name=args.project_name.strip(),
        mcp_server_name=server_name,
        figcraft_dir=figcraft_dir,
        progress_file=args.progress_file.strip() or "docs/PROGRESS.md",
    )
    block = f"{BEGIN_MARKER}\n{body}\n{END_MARKER}"

    agents_res = _write_marked_block(project_dir / "AGENTS.md", block, bool(args.dry_run))
    files: dict[str, Any] = {"AGENTS.md": agents_res}
    if not args.no_claude_md:
        files["CLAUDE.md"] = _write_marked_block(project_dir / "CLAUDE.md", block, bool(args.dry_run))

    print(
        json.dumps(
            {
                "dryRun": bool(args.dry_run),
                "agentsPath": agents_res["path"],
                "status": agents_res["status"],
                "backupPath": agents_res["backupPath"],
                "projectCode": project_code,
                "mcpServerName": server_name,
                "figcraftDir": figcraft_dir,
                "files": files,
            },
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Safe additive bootstrap helper for a single shared Mini Kanban MCP hub and FigCraft MCP."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Read-only hub, project binding, toolchain, and MCP config check.")
    p_status.add_argument("--project-dir", default=".")
    p_status.add_argument("--api-url", default=DEFAULT_API_URL)
    p_status.add_argument("--hub-registry", default="")
    p_status.set_defaults(func=cmd_status)

    p_hub = sub.add_parser("register-hub", help="Register the single shared Mini Kanban hub directory in hub.json.")
    p_hub.add_argument("--kanban-dir", required=True)
    p_hub.add_argument("--api-url", default=DEFAULT_API_URL)
    p_hub.add_argument("--ui-url", default=DEFAULT_UI_URL)
    p_hub.add_argument("--backup-dir", default="")
    p_hub.add_argument("--hub-registry", default="")
    p_hub.add_argument("--dry-run", action="store_true")
    p_hub.set_defaults(func=cmd_register_hub)

    p_env = sub.add_parser("prepare-env", help="Create local .env files, external backup locator, and hub registry.")
    p_env.add_argument("--kanban-dir", required=True)
    p_env.add_argument("--project-dir", required=True)
    p_env.add_argument("--backup-dir", default="")
    p_env.add_argument("--project-code", default="MK-APP")
    p_env.add_argument("--server-name", default="")
    p_env.add_argument("--figcraft-dir", default="")
    p_env.add_argument("--api-url", default=DEFAULT_API_URL)
    p_env.add_argument("--ui-url", default=DEFAULT_UI_URL)
    p_env.add_argument("--hub-registry", default="")
    p_env.add_argument("--admin-email", default="admin@example.com")
    p_env.add_argument("--update-locator", action="store_true")
    p_env.add_argument("--dry-run", action="store_true")
    p_env.set_defaults(func=cmd_prepare_env)

    p_prov = sub.add_parser("provision-project", help="Create/bind isolated project in shared hub without overwriting other projects.")
    p_prov.add_argument("--kanban-dir", required=True)
    p_prov.add_argument("--project-code", required=True)
    p_prov.add_argument("--project-name", required=True)
    p_prov.add_argument("--project-dir", default="")
    p_prov.add_argument("--api-url", default=DEFAULT_API_URL)
    p_prov.add_argument("--ui-url", default=DEFAULT_UI_URL)
    p_prov.add_argument("--server-name", default="")
    p_prov.add_argument("--key-name", default="")
    p_prov.add_argument("--wip-limit", type=int, default=3)
    p_prov.add_argument("--figcraft-dir", default="")
    p_prov.add_argument("--repo-url", default="")
    p_prov.add_argument("--require-figcraft-on-ui", choices=["true", "false"], default=None)
    p_prov.add_argument("--default-dod", action="append", default=[])
    p_prov.add_argument("--mcp-config", default="")
    p_prov.add_argument("--hub-registry", default="")
    p_prov.add_argument("--dry-run", action="store_true")
    p_prov.set_defaults(func=cmd_provision_project)

    p_rot = sub.add_parser(
        "rotate-project-key",
        help="Zero-downtime rotation of one project's MCP API key without modifying sibling projects.",
    )
    p_rot.add_argument("--kanban-dir", required=True)
    p_rot.add_argument("--project-code", required=True)
    p_rot.add_argument("--api-url", default=DEFAULT_API_URL)
    p_rot.add_argument("--server-name", default="")
    p_rot.add_argument("--key-name", default="")
    p_rot.add_argument("--expires-in-days", type=int, default=90)
    p_rot.add_argument("--mcp-config", default="")
    p_rot.add_argument("--revoke-old-key-id", default="")
    p_rot.add_argument("--revoke-previous-matching", action="store_true")
    p_rot.add_argument("--dry-run", action="store_true")
    p_rot.set_defaults(func=cmd_rotate_project_key)

    p_fc = sub.add_parser("register-figcraft-mcp", help="Register figcraft-cli mcp in a JSON MCP config file.")
    p_fc.add_argument("--mcp-config", required=True)
    p_fc.add_argument("--figcraft-bin", default="")
    p_fc.add_argument("--force", action="store_true")
    p_fc.add_argument("--dry-run", action="store_true")
    p_fc.set_defaults(func=cmd_register_figcraft)

    p_ag = sub.add_parser("install-agents-snippet", help="Additively bind project scope into AGENTS.md and CLAUDE.md.")
    p_ag.add_argument("--project-dir", required=True)
    p_ag.add_argument("--project-code", default="")
    p_ag.add_argument("--project-name", default="")
    p_ag.add_argument("--mcp-server-name", default="")
    p_ag.add_argument("--figcraft-dir", default="")
    p_ag.add_argument("--progress-file", default="docs/PROGRESS.md")
    p_ag.add_argument("--no-claude-md", action="store_true")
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
