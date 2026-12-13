"""P1 regression tests for the 12 December review: registry lost updates and corrupt registry handling."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import git_orchestrator as go  # noqa: E402


class RegistryTestCase(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.registry = Path(folder.name).resolve() / "shadow-worktrees" / "agents_registry.json"
        patcher = patch.object(go, "get_registry_path", return_value=self.registry)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.repo = Path(folder.name).resolve()

    @staticmethod
    def owner(agent: str) -> dict[str, object]:
        return {"agent_id": agent, "allowed_paths": ["src/" + agent], "status": "ACTIVE"}


class LostUpdateTests(RegistryTestCase):
    """Finding 1: a stale read-modify-write must not erase another agent's active ownership."""

    def test_stale_writer_is_rejected_and_first_owner_survives(self) -> None:
        first = go.load_agent_registry(self.repo)
        second = go.load_agent_registry(self.repo)
        first["worktrees"]["feat/a"] = self.owner("agent-a")
        go.save_agent_registry(self.repo, first)
        second["worktrees"]["feat/b"] = self.owner("agent-b")
        with self.assertRaisesRegex(ValueError, "CONCURRENCY_CONFLICT"):
            go.save_agent_registry(self.repo, second)
        stored = json.loads(self.registry.read_text(encoding="utf-8"))
        self.assertEqual(set(stored["worktrees"]), {"feat/a"})
        self.assertNotIn("_original", stored)

    def test_refreshed_writer_keeps_both_owners(self) -> None:
        first = go.load_agent_registry(self.repo)
        first["worktrees"]["feat/a"] = self.owner("agent-a")
        go.save_agent_registry(self.repo, first)
        refreshed = go.load_agent_registry(self.repo)
        refreshed["worktrees"]["feat/b"] = self.owner("agent-b")
        go.save_agent_registry(self.repo, refreshed)
        stored = json.loads(self.registry.read_text(encoding="utf-8"))
        self.assertEqual(set(stored["worktrees"]), {"feat/a", "feat/b"})


class CorruptRegistryTests(RegistryTestCase):
    """Finding 2: a corrupt registry blocks instead of being treated as empty."""

    def test_corrupt_or_malformed_registry_blocks(self) -> None:
        self.registry.parent.mkdir(parents=True)
        for content in ("{not json", "[]", '{"worktrees": []}', '{"worktrees": {"b": {"allowed_paths": ["x"]}}}',
                        '{"worktrees": {"b": {"agent_id": "a", "allowed_paths": "src"}}}',
                        '{"worktrees": {"b": {"agent_id": "a", "allowed_paths": [""]}}}'):
            with self.subTest(content=content):
                self.registry.write_text(content, encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, "BLOCKED_REGISTRY_CORRUPT"):
                    go.load_agent_registry(self.repo)

    def test_missing_registry_is_empty_and_writes_nothing(self) -> None:
        self.assertEqual(go.load_agent_registry(self.repo)["worktrees"], {})
        self.assertFalse(self.registry.parent.exists())


if __name__ == "__main__":
    unittest.main()
