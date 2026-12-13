import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import ai_runtime_verifier as verifier  # noqa: E402


class AiRuntimeVerifierTests(unittest.TestCase):
    def test_mutating_tool_safeguards(self) -> None:
        tool = dict(name="refund", mutating_or_financial=True, llm_supplied_args=["invoice_id"],
                    timeout_ms=1000, runtime_schema_validated=True, requires_hitl_confirmation=True,
                    supports_idempotency_key=True)
        spec = dict(tools=[tool], max_steps=5, server_injected_tenant_context=True)
        self.assertTrue(verifier.check_tool_spec(spec)["passed"])
        self.assertEqual(verifier.check_tool_spec(spec)["runtime"], "NOT_RUN")
        for patch in (dict(supports_idempotency_key=False), dict(mutating_or_financial="false"),
                      dict(timeout_ms=True), dict(llm_supplied_args=["rawSql"]),
                      dict(llm_supplied_args=["idempotencyKey"]), dict(llm_supplied_args=None)):
            with self.subTest(patch=patch):
                self.assertFalse(verifier.check_tool_spec(dict(spec, tools=[{**tool, **patch}]))["passed"])
        self.assertFalse(verifier.check_mcp_config({"writes_local_files": True})["passed"])
        result = verifier.check_mcp_config({"writes_local_files": True, "canonical_path_jail_enforced": True})
        self.assertTrue(result["passed"])
        self.assertEqual(result["runtime"], "NOT_RUN")

    def test_self_test_probes(self) -> None:
        res = verifier.run_self_test()
        self.assertTrue(res["all_passed"], f"Self-test failures: {res}")
        self.assertEqual(res["total_probes"], 7)

    def test_shell_command_tool_arg_rejected(self) -> None:
        res = verifier.check_tool_spec(
            {
                "max_steps": 4,
                "server_injected_tenant_context": True,
                "tools": [
                    {
                        "name": "run_helper",
                        "mutating_or_financial": False,
                        "llm_supplied_args": ["shell_command"],
                        "runtime_schema_validated": True,
                        "timeout_ms": 5000,
                    }
                ],
            }
        )
        self.assertFalse(res["passed"])


if __name__ == "__main__":
    unittest.main()
