"""The shipped templates must follow the rules SKILL.md states, and the scripts must fail safely."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "references"
sys.path.insert(0, str(ROOT / "scripts"))

import ops_hardening_verifier as ohv

NEW = "ghcr.io/org/app/api@sha256:" + "a" * 64
OLD = "ghcr.io/org/app/api@sha256:" + "b" * 64


def _blocks(prefix: str, language: str) -> list[str]:
    text = next(REFERENCES.glob(f"{prefix}-*.md")).read_text(encoding="utf-8")
    return re.findall(rf"```{language}\n(.*?)```", text, re.DOTALL)


def _find_bash() -> str | None:
    """Prefer Git Bash on Windows: System32 bash.exe is the WSL launcher."""
    if os.name != "nt":
        return shutil.which("bash")
    git = shutil.which("git")
    if git is None:
        return None
    for parent in Path(git).resolve().parents:
        candidate = parent / "bin" / "bash.exe"
        if candidate.is_file():
            return str(candidate)
    return None


BASH = _find_bash()


class TemplatePolicyTests(unittest.TestCase):
    def test_every_action_is_pinned_to_a_full_commit_sha(self) -> None:
        uses = re.findall(r"uses:\s*(\S+)", _blocks("04", "yaml")[0])
        self.assertGreaterEqual(len(uses), 2)
        for action in uses:
            self.assertRegex(action, r"@[0-9a-f]{40}$")

    def test_pipeline_never_builds_or_resets_on_the_server(self) -> None:
        workflow, script = _blocks("04", "yaml")[0], _blocks("04", "bash")[0]
        for forbidden in ("reset --hard", "git fetch", "git pull", "ssh-keyscan", ":latest"):
            self.assertNotIn(forbidden, workflow + script)
        self.assertNotIn("build", script.replace("--no-build", ""))
        self.assertIn("StrictHostKeyChecking=yes", workflow)
        self.assertIn("environment: production", workflow)

    def test_compose_template_passes_the_skills_own_verifier(self) -> None:
        compose = _blocks("01", "yaml")[0]
        self.assertTrue(all(v["code"] == "INCOMPLETE_CONFIG" for v in ohv.check_compose_text(compose)))
        rendered = re.sub(r"(?<!\$)\$\{[^}]+}", "fixture", compose)
        self.assertEqual(ohv.check_compose_text(rendered), [])
        self.assertNotIn("build:", compose)

    def test_kubernetes_bundle_contains_what_its_heading_promises(self) -> None:
        bundle = _blocks("05", "yaml")[0]
        for kind in ("Deployment", "PodDisruptionBudget", "HorizontalPodAutoscaler", "NetworkPolicy"):
            self.assertIn(f"kind: {kind}\n", bundle)
        self.assertNotRegex(bundle, r"(?m)^  replicas:")
        for image in re.findall(r"image:\s*(\S+)", bundle):
            self.assertIn("@sha256:", image)
        minimum = int(re.search(r"minReplicas: (\d+)", bundle).group(1))
        available = int(re.search(r"minAvailable: (\d+)", bundle).group(1))
        self.assertLess(available, minimum)


@unittest.skipUnless(BASH, "bash not available")
class ScriptBehaviourTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.app = self.home / "app"
        self.app.mkdir()

    def _stub(self, name: str, body: str) -> None:
        path = self.bin / name
        path.write_bytes(("#!/usr/bin/env bash\n" + body + "\n").encode())
        path.chmod(0o755)

    def _run(self, script: str, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        path = self.home / "script.sh"
        path.write_bytes(script.encode())
        command = 'PATH="$(cd "$STUBS" && pwd):$PATH"; exec bash "$@"'
        return subprocess.run(
            [BASH, "-c", command, "run", path.as_posix(), *args],
            env={**os.environ, "STUBS": self.bin.as_posix(), **env},
            capture_output=True, text=True, timeout=60,
        )

    def _deploy(self, image: str, healthy: str, previous: str | None = None) -> subprocess.CompletedProcess[str]:
        """`healthy` lists digests whose health check passes."""
        if previous:
            (self.app / ".release-image").write_bytes((previous + "\n").encode())
        self._stub("docker", 'case "$*" in *" up "*) printf "%s" "$API_IMAGE" > "$APP_DIR/running";; esac')
        self._stub("curl", 'grep -qF "$(cat "$APP_DIR/running")" <<< "$HEALTHY"')
        self._stub("sleep", "exit 0")
        return self._run(_blocks("04", "bash")[0], image, APP_DIR=self.app.as_posix(), HEALTHY=healthy, ATTEMPTS="2")

    def _release(self) -> str:
        return (self.app / ".release-image").read_text().strip()

    def test_healthy_deploy_records_the_digest_and_releases_the_lock(self) -> None:
        result = self._deploy(NEW, NEW, previous=OLD)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self._release(), NEW)
        self.assertFalse((self.app / ".deploy.lock").exists())

    def test_failed_deploy_restores_the_previous_digest(self) -> None:
        result = self._deploy(NEW, OLD, previous=OLD)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("ROLLED_BACK", result.stderr)
        self.assertEqual((self.app / "running").read_text(), OLD)
        self.assertEqual(self._release(), OLD)

    def test_first_failed_deploy_and_failed_rollback_are_reported_separately(self) -> None:
        self.assertEqual(self._deploy(NEW, "none").returncode, 4)
        self.assertEqual(self._deploy(NEW, "none", previous=OLD).returncode, 5)

    def test_mutable_or_injected_references_are_refused(self) -> None:
        for image in ("", "ghcr.io/org/api:latest", NEW[:-1], NEW + "; id", "ghcr.io/org/api@sha256:" + "A" * 64):
            with self.subTest(image=image):
                self.assertEqual(self._deploy(image, NEW).returncode, 2)
                self.assertFalse((self.app / "running").exists())

    def test_concurrent_deploy_is_refused_and_keeps_the_other_lock(self) -> None:
        (self.app / ".deploy.lock").mkdir()
        self.assertEqual(self._deploy(NEW, NEW).returncode, 3)
        self.assertTrue((self.app / ".deploy.lock").exists())

    def _backup(self, **env: str) -> subprocess.CompletedProcess[str]:
        remote = self.home / "remote"
        remote.mkdir(exist_ok=True)
        self._stub("pg_dump", '[ "${DUMP_FAIL:-}" ] && { printf partial; exit 1; }; printf PLAINTEXT')
        self._stub("age", "tr A-Z N-ZA-M")
        self._stub("rclone", 'case "$1" in copyto) [ "${UPLOAD_FAIL:-}" ] && exit 1; cp "$3" "$4";;'
                             ' cat) cat "$2"; [ -z "${CORRUPT:-}" ] || printf x;; esac')
        base = {"DB_ENGINE": "postgres", "DB_NAME": "app", "AGE_RECIPIENT": "age1test",
                "REMOTE": remote.as_posix(), "BACKUP_DIR": self.app.as_posix()}
        return self._run(_blocks("07", "bash")[0], **{**base, **env})

    def _old_backup(self) -> Path:
        old = self.app / "app_20200101T000000Z.postgres.age"
        old.write_bytes(b"old")
        os.utime(old, (1, 1))
        return old

    def test_backup_is_encrypted_uploaded_and_then_pruned(self) -> None:
        old = self._old_backup()
        unrelated = self.app / "other_db.age"
        unrelated.write_bytes(b"keep")
        os.utime(unrelated, (1, 1))
        result = self._backup()
        self.assertEqual(result.returncode, 0, result.stderr)
        uploaded = list((self.home / "remote").glob("app_*.age"))
        self.assertEqual(len(uploaded), 1)
        self.assertTrue(uploaded[0].with_name(uploaded[0].name + ".sha256").exists())
        for path in (*self.app.iterdir(), *(self.home / "remote").iterdir()):
            self.assertNotIn(b"PLAINTEXT", path.read_bytes())
        self.assertFalse(old.exists())
        self.assertTrue(unrelated.exists())

    def test_any_failure_exits_nonzero_and_keeps_old_backups(self) -> None:
        for failure in ("DUMP_FAIL", "UPLOAD_FAIL", "CORRUPT"):
            with self.subTest(failure=failure):
                old = self._old_backup()
                result = self._backup(**{failure: "1"})
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("BACKUP_OK", result.stdout)
                self.assertTrue(old.exists())
                self.assertEqual(list(self.app.glob("*.partial")), [])

    def test_missing_or_unsafe_configuration_is_refused(self) -> None:
        for env in ({"AGE_RECIPIENT": ""}, {"REMOTE": ""}, {"DB_ENGINE": "oracle"},
                    {"DB_NAME": "../x"}, {"RETENTION_DAYS": "0"}):
            with self.subTest(env=env):
                self.assertNotEqual(self._backup(**env).returncode, 0)
                self.assertEqual(list(self.home.rglob("*.age")), [])
        self.assertIn("unsafe DB_NAME", self._backup(DB_NAME="../x").stderr)


if __name__ == "__main__":
    unittest.main()
