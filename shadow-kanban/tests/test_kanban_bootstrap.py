"""Unit tests for shadow-kanban/scripts/kanban_bootstrap.py."""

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
    plaintext_key = "mk_live_abcd1234_SecretKeyValueForUnitTestOnly1234"
    created_scopes: list[str] = []

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _send(self, status: int, payload: dict[str, object]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/ready":
            self._send(200, {"success": True, "data": {"status": "ready"}})
            return
        if self.path == "/api/projects":
            self._send(200, {"success": True, "data": []})
            return
        self._send(404, {"success": False, "message": "not found"})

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
            self._send(201, {"success": True, "data": {"id": "00000000-0000-4000-8000-000000000001", "code": body["code"]}})
            return
        if self.path == "/api/projects/00000000-0000-4000-8000-000000000001/api-keys":
            type(self).created_scopes = list(body.get("scopes", []))
            self._send(
                201,
                {
                    "success": True,
                    "data": {
                        "key": {"id": "00000000-0000-4000-8000-000000000002", "keyPrefix": "mk_live_abcd1234"},
                        "plaintextKey": self.plaintext_key,
                    },
                },
            )
            return
        self._send(404, {"success": False, "message": "not found"})


class KanbanBootstrapTests(unittest.TestCase):
    def test_status_reports_unreachable_api_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = run_cli(["status", "--project-dir", tmp, "--api-url", "http://127.0.0.1:1"])
            self.assertEqual(code, 0, err)
            data = json.loads(out)
            self.assertFalse(data["apiReady"])
            self.assertFalse(data["locator"]["exists"])
            self.assertFalse(data["agentsSnippetInstalled"])
            self.assertEqual(data["miniKanbanRepo"], "https://github.com/RidhuanDEV/mini-kanban.git")

    def test_prepare_env_generates_secrets_safely_and_refuses_in_repo_backup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            kanban_dir = root / "mini-kanban"
            project_dir = root / "my-app"
            outside_backup = root / "backups"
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

            # Refuse backupDir inside project repository.
            bad_code, _out, bad_err = run_cli(
                ["prepare-env", "--kanban-dir", str(kanban_dir), "--project-dir", str(project_dir),
                 "--backup-dir", str(project_dir / "db-backups")]
            )
            self.assertEqual(bad_code, 1)
            self.assertIn("inside project repository", bad_err)

            code, out, err = run_cli(
                ["prepare-env", "--kanban-dir", str(kanban_dir), "--project-dir", str(project_dir),
                 "--backup-dir", str(outside_backup), "--project-code", "DEMO-1"]
            )
            self.assertEqual(code, 0, err)
            res = json.loads(out)
            self.assertEqual(res["actions"]["backendEnv"], "created")
            self.assertEqual(res["actions"]["frontendEnv"], "created")
            self.assertEqual(res["actions"]["locator"], "created")
            self.assertTrue(res["locatorGitignored"])

            env_map = kb.read_env_map(kanban_dir / "backend" / ".env")
            self.assertNotIn(env_map["ADMIN_PASSWORD"], out)
            self.assertNotIn(env_map["JWT_SECRET"], out)
            self.assertNotIn(env_map["POSTGRES_PASSWORD"], out)
            self.assertEqual(env_map["POSTGRES_DB"], "mini_kanban")

            # Re-run must keep existing backend/.env untouched.
            prev_pw = env_map["ADMIN_PASSWORD"]
            code2, out2, _ = run_cli(
                ["prepare-env", "--kanban-dir", str(kanban_dir), "--project-dir", str(project_dir),
                 "--backup-dir", str(outside_backup), "--project-code", "DEMO-1"]
            )
            self.assertEqual(code2, 0)
            self.assertEqual(json.loads(out2)["actions"]["backendEnv"], "kept")
            self.assertEqual(kb.read_env_map(kanban_dir / "backend" / ".env")["ADMIN_PASSWORD"], prev_pw)

    def test_provision_project_writes_mcp_config_without_echoing_secret(self) -> None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), _MockKanbanHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "backend").mkdir()
                (root / "backend" / ".env").write_text(
                    "ADMIN_EMAIL=admin@example.com\nADMIN_PASSWORD=unit-test-only-pw\n",
                    encoding="utf-8",
                )
                mcp_cfg = root / "mcp_config.json"
                mcp_cfg.write_text(json.dumps({"mcpServers": {"existing": {"command": "echo"}}}), encoding="utf-8")

                code, out, err = run_cli(
                    ["provision-project", "--kanban-dir", str(root), "--project-code", "TST-01",
                     "--project-name", "Test App", "--api-url", f"http://127.0.0.1:{port}",
                     "--mcp-config", str(mcp_cfg)]
                )
                self.assertEqual(code, 0, err)
                self.assertNotIn(_MockKanbanHandler.plaintext_key, out)
                self.assertNotIn("unit-test-only-pw", out)
                summary = json.loads(out)
                self.assertEqual(summary["keyPrefix"], "mk_live_abcd1234")
                self.assertNotIn("approve:adr", _MockKanbanHandler.created_scopes)
                self.assertTrue(summary["reloadRequired"])
                self.assertTrue(Path(summary["mcpConfig"]["backupPath"]).is_file())

                saved = json.loads(mcp_cfg.read_text(encoding="utf-8"))
                self.assertIn("existing", saved["mcpServers"])
                self.assertEqual(saved["mcpServers"]["mini-kanban"]["serverUrl"], f"http://127.0.0.1:{port}/api/mcp")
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

    def test_install_agents_snippet_is_additive_backed_up_and_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project_dir = Path(tmp)
            agents_md = project_dir / "AGENTS.md"
            agents_md.write_text("# Existing Project Rules\n\nKeep this untouched.\n", encoding="utf-8")

            code1, out1, err1 = run_cli(["install-agents-snippet", "--project-dir", str(project_dir)])
            self.assertEqual(code1, 0, err1)
            r1 = json.loads(out1)
            self.assertEqual(r1["status"], "appended")
            self.assertTrue(Path(r1["backupPath"]).is_file())
            text = agents_md.read_text(encoding="utf-8")
            self.assertIn("Keep this untouched.", text)
            self.assertIn(kb.BEGIN_MARKER, text)
            self.assertIn(kb.END_MARKER, text)

            code2, out2, _ = run_cli(["install-agents-snippet", "--project-dir", str(project_dir)])
            self.assertEqual(code2, 0)
            self.assertEqual(json.loads(out2)["status"], "unchanged")


if __name__ == "__main__":
    unittest.main()
