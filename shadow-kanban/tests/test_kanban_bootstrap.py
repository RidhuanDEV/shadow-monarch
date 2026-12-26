"""Unit tests for shadow-kanban/scripts/kanban_bootstrap.py (shared hub + multi-project isolation)."""

from __future__ import annotations

import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
import kanban_bootstrap as kb  # noqa: E402


def run_cli(argv: list[str]) -> tuple[int, str, str]:
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = kb.main(argv)
    return code, out.getvalue(), err.getvalue()


class _MockKanbanHandler(BaseHTTPRequestHandler):
    token = "mock-jwt-access-token"
    key_counter = 0
    created_scopes: list[str] = []
    projects: dict[str, dict[str, object]] = {}
    api_keys: dict[str, list[dict[str, object]]] = {}
    revoked_key_ids: list[str] = []
    last_settings: dict[str, object] = {}

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _send(self, status: int, payload: dict[str, object] | None) -> None:
        self.send_response(status)
        if payload is None:
            self.end_headers()
            return
        raw = json.dumps(payload).encode("utf-8")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/ready":
            self._send(200, {"success": True, "data": {"status": "ready"}})
            return
        if self.path == "/api/projects":
            self._send(200, {"success": True, "data": list(type(self).projects.values())})
            return
        if self.path.startswith("/api/projects/") and self.path.endswith("/workbench"):
            pid = self.path.split("/")[3]
            self._send(200, {"success": True, "data": {"apiKeys": list(type(self).api_keys.get(pid, []))}})
            return
        self._send(404, {"success": False, "message": "not found"})

    def do_DELETE(self) -> None:  # noqa: N802
        if self.path.startswith("/api/projects/") and "/api-keys/" in self.path:
            parts = self.path.split("/")
            pid = parts[3]
            kid = parts[5]
            type(self).revoked_key_ids.append(kid)
            for item in type(self).api_keys.get(pid, []):
                if item.get("id") == kid:
                    item["revokedAt"] = "2026-12-26T00:00:00Z"
            self._send(204, None)
            return
        self._send(404, {"success": False, "message": "not found"})

    def do_PATCH(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
        type(self).last_settings = body
        self._send(200, {"success": True, "data": body})

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
        if self.path == "/api/auth/login":
            if body.get("email") == "admin@example.com" and body.get("password"):
                self._send(200, {"success": True, "data": {"token": self.token}})
            else:
                self._send(401, {"success": False, "message": "invalid credentials"})
            return
        if self.path == "/api/projects":
            pid = f"00000000-0000-4000-8000-{len(type(self).projects) + 1:012d}"
            item = {"id": pid, "code": body["code"], "name": body.get("name", "")}
            type(self).projects[pid] = item
            type(self).last_settings = body
            self._send(201, {"success": True, "data": item})
            return
        if self.path.endswith("/api-keys"):
            pid = self.path.split("/")[3]
            type(self).key_counter += 1
            n = type(self).key_counter
            kid = f"00000000-0000-4000-9000-{n:012d}"
            prefix = f"mk_live_key{n:04d}"
            type(self).created_scopes = list(body.get("scopes", []))
            type(self).api_keys.setdefault(pid, []).append(
                {"id": kid, "name": str(body.get("name", "")), "keyPrefix": prefix, "revokedAt": None}
            )
            self._send(
                201,
                {
                    "success": True,
                    "data": {
                        "key": {"id": kid, "keyPrefix": prefix},
                        "plaintextKey": f"{prefix}_SecretKeyValueForUnitTestOnly1234",
                    },
                },
            )
            return
        self._send(404, {"success": False, "message": "not found"})


class KanbanBootstrapTests(unittest.TestCase):
    def setUp(self) -> None:
        _MockKanbanHandler.key_counter = 0
        _MockKanbanHandler.created_scopes = []
        _MockKanbanHandler.projects = {}
        _MockKanbanHandler.api_keys = {}
        _MockKanbanHandler.revoked_key_ids = []
        _MockKanbanHandler.last_settings = {}

    def test_status_reports_unreachable_api_and_registered_hub(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hub_dir = root / "Mini Kanban"
            (hub_dir / "backend").mkdir(parents=True)
            (hub_dir / "backend" / "go.mod").write_text("module minikanban/backend\n", encoding="utf-8")
            hub_reg = root / "hub.json"
            proj_dir = root / "ShadowCompany"
            proj_dir.mkdir()

            r_code, _r_out, r_err = run_cli(
                ["register-hub", "--kanban-dir", str(hub_dir), "--hub-registry", str(hub_reg)]
            )
            self.assertEqual(r_code, 0, r_err)

            code, out, err = run_cli(
                ["status", "--project-dir", str(proj_dir), "--api-url", "http://127.0.0.1:1", "--hub-registry", str(hub_reg)]
            )
            self.assertEqual(code, 0, err)
            data = json.loads(out)
            self.assertFalse(data["apiReady"])
            self.assertTrue(data["hub"]["registered"])
            self.assertTrue(data["hub"]["kanbanRootExists"])
            self.assertTrue(data["hub"]["neverSuggestDuplicateClone"])
            self.assertFalse(data["projectBinding"]["agentsMdSynced"])
            self.assertFalse(data["projectBinding"]["claudeMdSynced"])

    def test_prepare_env_generates_secrets_safely_and_refuses_in_repo_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kanban_dir = root / "mini-kanban"
            project_dir = root / "my-app"
            outside_backup = root / "backups"
            hub_reg = root / "hub.json"
            (kanban_dir / "backend").mkdir(parents=True)
            (kanban_dir / "frontend").mkdir(parents=True)
            project_dir.mkdir(parents=True)
            (kanban_dir / "backend" / ".env.example").write_text(
                "JWT_SECRET=placeholder\nPOSTGRES_USER=backend\nPOSTGRES_PASSWORD=backend\n"
                "POSTGRES_DB=backend\nDATABASE_URL=postgres://old\nDATABASE_URL_DOCKER=postgresql://old\n"
                "ADMIN_EMAIL=admin@example.com\nADMIN_PASSWORD=old\nUSER_PASSWORD=old\nCOMPOSE_PROJECT_NAME=old\n",
                encoding="utf-8",
            )
            (kanban_dir / "frontend" / ".env.example").write_text("BACKEND_URL=http://127.0.0.1:8080\n", encoding="utf-8")
            (project_dir / ".gitignore").write_text(".kanban-local.json\n", encoding="utf-8")

            bad_code, _out, bad_err = run_cli(
                ["prepare-env", "--kanban-dir", str(kanban_dir), "--project-dir", str(project_dir),
                 "--backup-dir", str(project_dir / "db-backups"), "--hub-registry", str(hub_reg)]
            )
            self.assertEqual(bad_code, 1)
            self.assertIn("inside project repository", bad_err)

            code, out, err = run_cli(
                ["prepare-env", "--kanban-dir", str(kanban_dir), "--project-dir", str(project_dir),
                 "--backup-dir", str(outside_backup), "--project-code", "DEMO-1",
                 "--figcraft-dir", "designs/demo-1", "--hub-registry", str(hub_reg)]
            )
            self.assertEqual(code, 0, err)
            res = json.loads(out)
            self.assertEqual(res["actions"]["backendEnv"], "created")
            self.assertEqual(res["mcpServerName"], "mini-kanban-demo-1")
            self.assertEqual(res["figcraftDir"], "designs/demo-1")
            self.assertTrue(res["locatorGitignored"])
            self.assertTrue(hub_reg.is_file())

            env_map = kb.read_env_map(kanban_dir / "backend" / ".env")
            self.assertNotIn(env_map["ADMIN_PASSWORD"], out)
            self.assertNotIn(env_map["JWT_SECRET"], out)
            self.assertNotIn(env_map["POSTGRES_PASSWORD"], out)

            prev_pw = env_map["ADMIN_PASSWORD"]
            code2, out2, _ = run_cli(
                ["prepare-env", "--kanban-dir", str(kanban_dir), "--project-dir", str(project_dir),
                 "--backup-dir", str(outside_backup), "--project-code", "DEMO-1", "--hub-registry", str(hub_reg)]
            )
            self.assertEqual(code2, 0)
            self.assertEqual(json.loads(out2)["actions"]["backendEnv"], "kept")
            self.assertEqual(kb.read_env_map(kanban_dir / "backend" / ".env")["ADMIN_PASSWORD"], prev_pw)

    def test_multi_project_isolation_in_json_and_toml_without_overwriting(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), _MockKanbanHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                hub_dir = root / "hub"
                (hub_dir / "backend").mkdir(parents=True)
                (hub_dir / "backend" / ".env").write_text(
                    "ADMIN_EMAIL=admin@example.com\nADMIN_PASSWORD=unit-test-only-pw\n",
                    encoding="utf-8",
                )
                hub_reg = root / "hub.json"
                mcp_json = root / "mcp_config.json"
                mcp_json.write_text(json.dumps({"mcpServers": {"existing": {"command": "echo"}}}), encoding="utf-8")
                mcp_toml = root / "config.toml"
                mcp_toml.write_text("[mcp_servers.other]\ncommand = \"node\"\n", encoding="utf-8")

                # Provision Alpha and Beta into the SAME JSON config -> both must coexist under unique names.
                c1, out1, err1 = run_cli(
                    ["provision-project", "--kanban-dir", str(hub_dir), "--project-code", "ALPHA-01",
                     "--project-name", "Alpha App", "--figcraft-dir", "designs/alpha",
                     "--api-url", f"http://127.0.0.1:{port}", "--mcp-config", str(mcp_json),
                     "--hub-registry", str(hub_reg)]
                )
                self.assertEqual(c1, 0, err1)
                self.assertNotIn("SecretKeyValueForUnitTestOnly", out1)
                self.assertEqual(_MockKanbanHandler.last_settings["figcraftDir"], "designs/alpha")

                c2, out2, err2 = run_cli(
                    ["provision-project", "--kanban-dir", str(hub_dir), "--project-code", "SHADOW-CO",
                     "--project-name", "ShadowCompany", "--figcraft-dir", "designs/shadow-company",
                     "--default-dod", "Tests pass", "--require-figcraft-on-ui", "true",
                     "--api-url", f"http://127.0.0.1:{port}", "--mcp-config", str(mcp_json),
                     "--hub-registry", str(hub_reg)]
                )
                self.assertEqual(c2, 0, err2)
                self.assertNotIn("SecretKeyValueForUnitTestOnly", out2)
                self.assertEqual(json.loads(out2)["mcpServerName"], "mini-kanban-shadow-co")
                self.assertEqual(_MockKanbanHandler.last_settings["defaultDodTemplate"], ["Tests pass"])

                saved_json = json.loads(mcp_json.read_text(encoding="utf-8"))
                self.assertIn("existing", saved_json["mcpServers"])
                self.assertIn("mini-kanban-alpha-01", saved_json["mcpServers"])
                self.assertIn("mini-kanban-shadow-co", saved_json["mcpServers"])
                self.assertNotEqual(
                    saved_json["mcpServers"]["mini-kanban-alpha-01"]["headers"]["Authorization"],
                    saved_json["mcpServers"]["mini-kanban-shadow-co"]["headers"]["Authorization"],
                )

                # Also verify TOML config (Codex) preserves other servers and isolates per project.
                ct, out_t, err_t = run_cli(
                    ["provision-project", "--kanban-dir", str(hub_dir), "--project-code", "SHADOW-CO",
                     "--project-name", "ShadowCompany", "--api-url", f"http://127.0.0.1:{port}",
                     "--mcp-config", str(mcp_toml), "--hub-registry", str(hub_reg)]
                )
                self.assertEqual(ct, 0, err_t)
                self.assertNotIn("SecretKeyValueForUnitTestOnly", out_t)
                toml_text = mcp_toml.read_text(encoding="utf-8")
                self.assertIn("[mcp_servers.other]", toml_text)
                self.assertIn('[mcp_servers."mini-kanban-shadow-co"]', toml_text)
        finally:
            server.shutdown()
            server.server_close()

    def test_register_figcraft_mcp_preserves_existing_and_supports_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_bin = root / "figcraft-cli"
            fake_bin.write_text("stub", encoding="utf-8")
            mcp_cfg = root / "mcp.json"
            mcp_cfg.write_text(json.dumps({"mcpServers": {"other": {"command": "node"}}}), encoding="utf-8")

            dry_code, dry_out, dry_err = run_cli(
                ["register-figcraft-mcp", "--mcp-config", str(mcp_cfg), "--figcraft-bin", str(fake_bin), "--dry-run"]
            )
            self.assertEqual(dry_code, 0, dry_err)
            self.assertTrue(json.loads(dry_out)["dryRun"])
            self.assertNotIn("figcraft", json.loads(mcp_cfg.read_text(encoding="utf-8"))["mcpServers"])

            code, out, err = run_cli(
                ["register-figcraft-mcp", "--mcp-config", str(mcp_cfg), "--figcraft-bin", str(fake_bin)]
            )
            self.assertEqual(code, 0, err)
            res = json.loads(out)
            self.assertEqual(res["status"], "updated")
            self.assertTrue(Path(res["backupPath"]).is_file())
            saved = json.loads(mcp_cfg.read_text(encoding="utf-8"))
            self.assertIn("other", saved["mcpServers"])
            self.assertEqual(saved["mcpServers"]["figcraft"]["args"], ["mcp"])

    def test_install_agents_and_claude_snippet_binds_project_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp)
            agents_md = project_dir / "AGENTS.md"
            agents_md.write_text("# Existing Project Rules\n\nKeep this untouched.\n", encoding="utf-8")

            code1, out1, err1 = run_cli(
                ["install-agents-snippet", "--project-dir", str(project_dir),
                 "--project-code", "SHADOW-CO", "--project-name", "ShadowCompany",
                 "--mcp-server-name", "mini-kanban-shadow-co", "--figcraft-dir", "designs/shadow-company"]
            )
            self.assertEqual(code1, 0, err1)
            r1 = json.loads(out1)
            self.assertEqual(r1["files"]["AGENTS.md"]["status"], "appended")
            self.assertEqual(r1["files"]["CLAUDE.md"]["status"], "created")
            self.assertTrue(Path(r1["files"]["AGENTS.md"]["backupPath"]).is_file())

            for name in ("AGENTS.md", "CLAUDE.md"):
                text = (project_dir / name).read_text(encoding="utf-8")
                self.assertIn("SHADOW-CO", text)
                self.assertIn("mini-kanban-shadow-co", text)
                self.assertIn("designs/shadow-company", text)
                self.assertNotIn("{{PROJECT_CODE}}", text)
            self.assertIn("Keep this untouched.", agents_md.read_text(encoding="utf-8"))

            code2, out2, _ = run_cli(
                ["install-agents-snippet", "--project-dir", str(project_dir),
                 "--project-code", "SHADOW-CO", "--project-name", "ShadowCompany",
                 "--mcp-server-name", "mini-kanban-shadow-co", "--figcraft-dir", "designs/shadow-company"]
            )
            self.assertEqual(code2, 0)
            r2 = json.loads(out2)
            self.assertEqual(r2["files"]["AGENTS.md"]["status"], "unchanged")
            self.assertEqual(r2["files"]["CLAUDE.md"]["status"], "unchanged")

    def test_rotate_project_key_zero_downtime_and_sibling_isolation(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), _MockKanbanHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                hub_dir = root / "hub"
                (hub_dir / "backend").mkdir(parents=True)
                (hub_dir / "backend" / ".env").write_text(
                    "ADMIN_EMAIL=admin@example.com\nADMIN_PASSWORD=unit-test-only-pw\n",
                    encoding="utf-8",
                )
                hub_reg = root / "hub.json"
                mcp_json = root / "mcp_config.json"
                mcp_toml = root / "config.toml"

                c1, _o1, e1 = run_cli(
                    ["provision-project", "--kanban-dir", str(hub_dir), "--project-code", "ALPHA-01",
                     "--project-name", "Alpha", "--api-url", f"http://127.0.0.1:{port}",
                     "--mcp-config", str(mcp_json), "--hub-registry", str(hub_reg)]
                )
                self.assertEqual(c1, 0, e1)
                c2, _o2, e2 = run_cli(
                    ["provision-project", "--kanban-dir", str(hub_dir), "--project-code", "BETA-02",
                     "--project-name", "Beta", "--api-url", f"http://127.0.0.1:{port}",
                     "--mcp-config", str(mcp_json), "--hub-registry", str(hub_reg)]
                )
                self.assertEqual(c2, 0, e2)
                before_json = json.loads(mcp_json.read_text(encoding="utf-8"))
                alpha_auth_before = before_json["mcpServers"]["mini-kanban-alpha-01"]["headers"]["Authorization"]
                beta_auth_before = before_json["mcpServers"]["mini-kanban-beta-02"]["headers"]["Authorization"]

                dry_c, dry_o, dry_e = run_cli(
                    ["rotate-project-key", "--kanban-dir", str(hub_dir), "--project-code", "BETA-02",
                     "--api-url", f"http://127.0.0.1:{port}", "--mcp-config", str(mcp_json),
                     "--revoke-previous-matching", "--dry-run"]
                )
                self.assertEqual(dry_c, 0, dry_e)
                self.assertTrue(json.loads(dry_o)["dryRun"])
                self.assertEqual(_MockKanbanHandler.revoked_key_ids, [])

                rot_c, rot_o, rot_e = run_cli(
                    ["rotate-project-key", "--kanban-dir", str(hub_dir), "--project-code", "BETA-02",
                     "--api-url", f"http://127.0.0.1:{port}", "--mcp-config", str(mcp_json),
                     "--revoke-previous-matching"]
                )
                self.assertEqual(rot_c, 0, rot_e)
                self.assertNotIn("SecretKeyValueForUnitTestOnly", rot_o)
                rot_res = json.loads(rot_o)
                self.assertEqual(rot_res["revokedKeyIds"], ["00000000-0000-4000-9000-000000000002"])
                self.assertTrue(Path(rot_res["mcpConfig"]["backupPath"]).is_file())

                after_json = json.loads(mcp_json.read_text(encoding="utf-8"))
                self.assertEqual(after_json["mcpServers"]["mini-kanban-alpha-01"]["headers"]["Authorization"], alpha_auth_before)
                self.assertNotEqual(after_json["mcpServers"]["mini-kanban-beta-02"]["headers"]["Authorization"], beta_auth_before)

                # Also rotate into TOML while preserving sibling entry.
                mcp_toml.write_text('[mcp_servers."mini-kanban-alpha-01"]\nurl = "http://old"\n', encoding="utf-8")
                rt_c, rt_o, rt_e = run_cli(
                    ["rotate-project-key", "--kanban-dir", str(hub_dir), "--project-code", "BETA-02",
                     "--api-url", f"http://127.0.0.1:{port}", "--mcp-config", str(mcp_toml),
                     "--revoke-previous-matching"]
                )
                self.assertEqual(rt_c, 0, rt_e)
                self.assertNotIn("SecretKeyValueForUnitTestOnly", rt_o)
                toml_txt = mcp_toml.read_text(encoding="utf-8")
                self.assertIn('[mcp_servers."mini-kanban-alpha-01"]', toml_txt)
                self.assertIn('[mcp_servers."mini-kanban-beta-02"]', toml_txt)
        finally:
            server.shutdown()
            server.server_close()

    def test_status_detects_stale_hub_and_port_conflict(self) -> None:
        class _ForeignHandler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                return

            def do_GET(self) -> None:  # noqa: N802
                self.send_response(404)
                self.end_headers()

        foreign = ThreadingHTTPServer(("127.0.0.1", 0), _ForeignHandler)
        port = foreign.server_address[1]
        thread = threading.Thread(target=foreign.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                hub_reg = root / "hub.json"
                proj_dir = root / "proj"
                proj_dir.mkdir()
                missing_hub = root / "moved-away-hub"
                hub_reg.write_text(
                    json.dumps(
                        {
                            "kanbanRoot": str(missing_hub),
                            "apiUrl": f"http://127.0.0.1:{port}",
                            "uiUrl": "http://127.0.0.1:5173",
                            "projects": {},
                        }
                    ),
                    encoding="utf-8",
                )
                code, out, err = run_cli(
                    ["status", "--project-dir", str(proj_dir), "--hub-registry", str(hub_reg)]
                )
                self.assertEqual(code, 0, err)
                data = json.loads(out)
                self.assertFalse(data["apiReady"])
                self.assertTrue(data["tcpPortOpen"])
                self.assertTrue(data["portConflictSuspected"])
                self.assertTrue(data["stalePath"])
                self.assertTrue(bool(data["recoveryHint"]))
        finally:
            foreign.shutdown()
            foreign.server_close()


if __name__ == "__main__":
    unittest.main()
