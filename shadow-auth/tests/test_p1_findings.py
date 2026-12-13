"""P1 regression tests for the 12 December review: same-origin returnTo and atomic refresh-family revocation."""
from __future__ import annotations

import re
import shutil
import subprocess
import unittest
from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[1] / "references"
NODE = shutil.which("node")


def ts_block(reference: str, marker: str) -> str:
    text = (REFERENCES / reference).read_text(encoding="utf-8")
    for body in re.findall(r"```(?:ts|typescript)\n(.*?)```", text, re.S):
        if marker in body:
            return body
    raise AssertionError(f"{marker} code block missing from {reference}")


def run_ts(source: str) -> subprocess.CompletedProcess[str]:
    if NODE is None:
        raise unittest.SkipTest("node is not installed")
    return subprocess.run([NODE, "--input-type=module-typescript", "-"], input=source, capture_output=True,
                          text=True, encoding="utf-8", timeout=30, check=False)


class ReturnPathSameOriginTests(unittest.TestCase):
    """Finding 1: the published returnTo helper must keep redirects on the configured origin."""

    def test_reference_helper_rejects_off_origin_targets(self) -> None:
        checks = r"""
import assert from 'node:assert/strict'
const origin = 'https://app.example'
assert.equal(returnPath('/dash?tab=1#top', origin), '/dash?tab=1#top')
for (const hostile of ['//evil.example', '/\\evil.example', 'https://evil.example/x', 'javascript:alert(1)',
                       '/a/../..//evil.example', '/\tevil', '/x\u0000', '', 'dash', 'http://app.example/x']) {
  assert.equal(returnPath(hostile, origin), '/', JSON.stringify(hostile))
}
"""
        proc = run_ts(ts_block("02-oauth2-oidc-and-pkce-flows.md", "returnPath") + checks)
        self.assertEqual(proc.returncode, 0, proc.stderr)


class RefreshFamilyRevocationContractTests(unittest.TestCase):
    """Finding 3: documentation contract only; no runnable store ships with the skill."""

    def test_reference_keeps_atomic_rotation_rules(self) -> None:
        text = re.sub(r"\s+", " ", (REFERENCES / "04-jwt-jwks-and-key-rotation.md").read_text(encoding="utf-8"))
        for rule in ("lock the family row first",
                     "commit the revocation before returning the replay outcome",
                     "UNIQUE(predecessor_id)",
                     "Release the new secret only after confirmed commit",
                     "Never create another successor",
                     "COMMIT_OUTCOME_UNKNOWN"):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)


if __name__ == "__main__":
    unittest.main()
