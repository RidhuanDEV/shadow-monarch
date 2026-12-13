"""Read-only regression checks across the December skill review."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
for owner in ("shadow-quality", "shadow-doc", "shadow-init", "shadow-git", "context7", "shadow-bootstrap",
              "shadow-compat", "shadow-debug", "shadow-discovery", "shadow-prompt", "antislop"):
    sys.path.insert(0, str(ROOT / owner / "scripts"))

import antislop_settings
import compat_deprecation_verifier as compat
import debug_hypothesis_gate as debug
import git_orchestrator as git
import preview_scaffold
import prompt_menu
import resolve_installed_version as resolver
import shadow_gate as gate
import shadow_init
import sla_ambiguity
import v2_core as doc
import atomic_publish


class ReviewTests(unittest.TestCase):
    def test_gate_scope_and_rename(self):
        records = "R  tests/naïve name.ts\0old.ts\0?? nested/file.ts\0"
        with patch.object(gate, "git_output", return_value=records):
            self.assertEqual(gate.get_git_modified_files(ROOT), [ROOT / "tests/naïve name.ts", ROOT / "nested/file.ts"])
        with patch.object(gate, "git_output", side_effect=["base", "head", "head", "", "bad.ts\0"]):
            self.assertEqual(gate.comparison(ROOT, "base", "HEAD")[2], [ROOT / "bad.ts"])
        with patch.object(Path, "read_text", return_value="let x: any"):
            self.assertEqual(gate.check_strict_typescript(ROOT / "bad.ts", "bad.ts")[0]["code"], "STRICT_TYPING_ANY")
        empty = gate.run_shadow_gate(ROOT / "shadow-quality/tests", [])
        self.assertEqual(empty["scan_status"], "EMPTY_SCOPE")
        self.assertFalse(empty["passed"])

    def test_compiler_receipt_and_directive(self):
        name = "tests/input.negative.test.ts"
        receipt = dict(head="h", compiler="tsc", executed=True, exit_code=0, files={name: "digest"})
        check = gate.verified_compilation
        self.assertTrue(check(receipt, "h", name, "digest"))
        for changed in (dict(exit_code=1), dict(head="stale"), dict(files={}), dict(executed=False), dict(exit_code=False)):
            self.assertFalse(check({**receipt, **changed}, "h", name, "digest"))
        for text, path, compiled, allowed in [
            ("// @ts-expect-error: rejects strings", name, True, True),
            ("// @ts-expect-error: rejects strings", name, False, False),
            ("// @ts-expect-error: rejects strings", "src/app.ts", True, False),
            ("// @ts-expect-error", name, True, False),
            ("// @ts-ignore", name, True, False),
        ]:
            with patch.object(Path, "read_text", return_value=text):
                self.assertEqual(not gate.check_strict_typescript(Path(path), path, compiled), allowed)

    def test_document_provenance(self):
        block = dict(id="B", kind="paragraph", status="PASS", source_refs=["CR-7"], body="example")
        source = dict(source_id="CR-7", reference="report", subject_revision="rev")
        data = dict(blocks=[block], document_id="doc", subject_revision="rev", revision="1.0", status="DRAFT")
        for sources, error in [([], "UNREGISTERED_SOURCE_REF"), ([source, source], "UNREGISTERED_SOURCE_REF"),
                               ([dict(source, reference=" ")], "UNREGISTERED_SOURCE_REF"),
                               ([dict(source, subject_revision="old")], "STALE_EVIDENCE"), ([source], None)]:
            issues = doc.validate_document_v2(dict(data, sources=sources), strict=True)["issues"]
            codes = {i["code"] for i in issues} & {"UNREGISTERED_SOURCE_REF", "STALE_EVIDENCE"}
            self.assertEqual(codes, {error} if error else set())
        updated, diff = doc.selective_update_v2(data, "B", new_body="new")
        self.assertEqual(doc.compute_full_hash(updated), diff["after_hash"])
        self.assertEqual(updated["history"][-1]["after_hash"], updated["hash"])
        updated["title"] = "unrecorded edit"
        with self.assertRaisesRegex(RuntimeError, "CONCURRENCY_CONFLICT"):
            doc.selective_update_v2(updated, "B", expected_hash=updated["hash"])

    def test_stale_writer_and_registry(self):
        with patch.object(atomic_publish, "snapshot", return_value=b"second"), patch.object(Path, "mkdir") as mkdir:
            with self.assertRaisesRegex(ValueError, "CONCURRENCY_CONFLICT"):
                atomic_publish.publish_locked(ROOT / "record", b"mine", b"first")
            mkdir.assert_not_called()
        with patch.object(git, "get_registry_path", return_value=ROOT / "registry"), patch.object(git, "snapshot", return_value=b"{"):
            with self.assertRaisesRegex(RuntimeError, "BLOCKED_REGISTRY_CORRUPT"):
                git.load_agent_registry(ROOT)
        self.assertTrue(git.path_owned("src/api/routes.ts", "src/api/"))
        self.assertFalse(git.path_owned("src/api-private/routes.ts", "src/api"))
        self.assertFalse(git.path_owned("src/api/../app.ts", "src/api/"))

    def test_publish_isolated_temp_and_failed_replace(self):
        with patch.object(atomic_publish, "snapshot", return_value=None), patch.object(Path, "mkdir"), \
             patch.object(atomic_publish.tempfile, "NamedTemporaryFile") as create, \
             patch.object(atomic_publish.os, "replace") as replace, patch.object(atomic_publish.os, "fsync"), \
             patch.object(Path, "unlink"):
            create.return_value.__enter__.return_value.name = "virtual-temp"
            with self.assertRaises(OSError):
                atomic_publish.publish_locked(ROOT / "fixture", b"new", None, simulate_fail=True)
            replace.assert_not_called()
            atomic_publish.publish_locked(ROOT / "fixture", b"new", None)
            replace.assert_called_once_with("virtual-temp", ROOT / "fixture")
            self.assertEqual(create.call_count, 2)

    def test_stale_git_preview(self):
        preview = dict(has_git_conflicts=False, source_ahead_of_target=1, source_sha="fresh", target_sha="target")
        with patch.object(git, "list_worktrees_detailed", return_value=[]), patch.object(
                git, "load_agent_registry", return_value={}), patch.object(
                git, "predict_conflicts_and_risks", return_value=preview), patch.object(git, "run_git") as run:
            with self.assertRaisesRegex(RuntimeError, "STALE_EVIDENCE"):
                git.integrate_feature_branch(ROOT, "feature", "main", True, "old", "target")
            run.assert_not_called()

    def test_menu_surfaces_and_missing_reference(self):
        menu = prompt_menu.parse(prompt_menu.MENU.read_text(encoding="utf8"))
        def walk(picks):
            return prompt_menu.walk(menu, picks.split())
        self.assertIn("shadow-idds", walk("1 1 2 1 4")["load"])
        self.assertEqual(walk("4 2 1 1 4")["load"], ["shadow-doc"])
        with self.assertRaises(ValueError):
            walk("1 1 2 1 1,4")
        with patch.object(prompt_menu, "resolve_ref", return_value=[]), self.assertRaisesRegex(ValueError, "Missing"):
            walk("1 1 2 1 4")

    def test_independent_deadlines_and_settings(self):
        questions = sla_ambiguity.detect("7 business days, 7 hari, 7 days and 2 hari kerja")["questions"]
        self.assertEqual(len(set(questions)), 2)
        for raw in ("{}", "null", "{", '{"mode":"ask"}'):
            self.assertTrue(antislop_settings.parse(raw)["needs_choice"])
        self.assertEqual(antislop_settings.parse('{"mode":"during"}', "after")["effective_mode"], "after")

    def test_declared_dependencies(self):
        with patch.object(shadow_init, "read_text", return_value="# fastapi\npytest==8 # django"):
            self.assertEqual(shadow_init.declared_python_packages(Path("requirements.txt")), {"pytest"})
        manifest = '[project]\ndescription="Django"\ndependencies=["fastapi"]\n[dependency-groups]\ndev=["ruff"]'
        with patch.object(shadow_init, "read_text", return_value=manifest):
            self.assertEqual(shadow_init.declared_python_packages(Path("pyproject.toml")), {"fastapi", "ruff"})

    def test_workspace_resolution(self):
        workspace = ROOT / "packages/app"
        installed = ROOT / "node_modules/next/package.json"
        with patch.object(Path, "is_file", lambda path: path == installed), patch.object(
                resolver, "_read_json", return_value={"version": "14.2.3"}):
            self.assertEqual(resolver.resolve(workspace, "next")["major"], 14)
        with patch.object(Path, "is_file", return_value=False), patch.object(resolver, "_read_json",
                return_value={"packages": {"node_modules/next": {"version": "14.2.3"}}}):
            self.assertEqual(resolver.resolve(workspace, "next")["status"], "LOCKED_NOT_INSTALLED")
        self.assertEqual(resolver.resolve(workspace, "../other")["status"], "INVALID_PACKAGE")

    def test_scaffold_linked_ancestor(self):
        self.assertEqual(preview_scaffold.preview(ROOT / "nonexistent-preview", "cli", [])["status"], "PREVIEW")
        with patch.object(Path, "is_symlink", lambda p: p.name == "linked"), self.assertRaises(ValueError):
            preview_scaffold.preview(ROOT / "linked/missing/project", "cli", [])

    def test_compatibility(self):
        for value in (None, {}, {"old_request_fields": {}}):
            self.assertTrue(compat.check_compat_spec({"contract_diff": value}))
        a = dict(amount=dict(type="number", required=True))
        b = dict(amount=dict(type="string", required=True))
        problems = compat.check_compat_spec(dict(contract_diff=dict(old_request_fields=a, new_request_fields=b)))
        self.assertIn("BREAKING_REQUEST_TYPE_CHANGED", {p["code"] for p in problems})
        self.assertFalse(compat.check_compat_spec(dict(deprecation=dict(
            profile="deprecated_supported", Deprecation="@1767225600", Link='<https://example.org>; rel="deprecation"'))))

    def test_failed_runner_is_not_a_reproduction(self):
        identity = dict(command="pytest", fixture="fixture", test_id="retry")
        after = dict(identity, phase="after_fix", outcome="PASSED", exit_code=0)
        before = dict(identity, phase="before_fix", outcome="ASSERTION_FAILED", exit_code=1)
        report = dict(symptom="repeat", root_cause="missing key", single_hypothesis_rationale="direct observation",
                      hypotheses_tested=[dict(status="CONFIRMED", probe_result="two writes", disconfirming_observation="one write")])
        def check(*rows):
            return debug.validate_debug_report(dict(report, evidence=list(rows)))
        self.assertEqual(check(before, after)["status"], "VERIFIED_FIX")
        self.assertFalse(check(dict(before, exit_code=5), after)["valid"])
        self.assertFalse(check(dict(before, test_id="other"), after)["valid"])
        result = debug.validate_debug_report(dict(report, evidence=[after], reproduction_infeasible_reason="lost fixture"))
        self.assertEqual((result["status"], result["rca"]), ("MITIGATION_VERIFIED", "UNCONFIRMED"))


if __name__ == "__main__":
    unittest.main()
