import copy
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import api_contract_verifier as verifier  # noqa: E402


class ApiContractVerifierTests(unittest.TestCase):
    def test_self_test_probes(self) -> None:
        res = verifier.run_self_test()
        self.assertTrue(res["all_passed"], f"Self-test failures: {res}")
        self.assertEqual(res["total_probes"], 7)

    def test_duplicate_operation_id_rejected(self) -> None:
        res = verifier.check_openapi_contract(
            {
                "openapi": "3.1.0",
                "paths": {
                    "/a": {"get": {"operationId": "dupOp"}},
                    "/b": {"get": {"operationId": "dupOp"}},
                },
            }
        )
        self.assertFalse(res["passed"])
        self.assertTrue(any("duplicate operationId" in e for e in res["errors"]))

    def test_python_traceback_in_error_detail_rejected(self) -> None:
        res = verifier.check_problem_json(
            {
                "content_type": "application/problem+json",
                "body": {
                    "type": "about:blank",
                    "title": "Internal Server Error",
                    "status": 500,
                    "detail": "Traceback (most recent call last): File app.py line 10",
                },
            }
        )
        self.assertFalse(res["passed"])


    def test_profile_and_observed_transport(self) -> None:
        payload = {"title": "Not found", "status": 404}
        self.assertTrue(verifier.check_problem_json(payload)["passed"])
        self.assertFalse(verifier.check_problem_json(payload, project_problem_profile=True)["passed"])
        self.assertFalse(verifier.check_problem_json({"body": payload, "http_status": 400})["passed"])
        self.assertFalse(verifier.check_problem_json({"body": payload, "content_type": "application/problem+jsonx"})["passed"])

    def test_header_inheritance_and_operation_override(self) -> None:
        spec = verifier.example_contract(["sku"], ["id"])
        item = spec["paths"]["/orders"]
        item["post"].update({"operationId": "create", "x-requires-idempotency": True})
        param = {"name": "Idempotency-Key", "in": "header", "required": True, "schema": {"type": "string"}}
        spec["components"] = {"parameters": {"Key": param}}
        item["parameters"] = [{"$ref": "#/components/parameters/Key"}]
        self.assertTrue(verifier.check_openapi_contract(spec)["passed"])
        item["post"]["parameters"] = [dict(param, required=False)]
        self.assertFalse(verifier.check_openapi_contract(spec)["passed"])
        param["in"] = "query"
        item["post"]["parameters"] = []
        self.assertFalse(verifier.check_openapi_contract(spec)["passed"])

    def test_ref_diff_and_incomplete(self) -> None:
        old = verifier.example_contract(["sku"], ["id", "status"])
        new = verifier.example_contract(["sku", "tax_id"], ["id"])
        post = new["paths"]["/orders"]["post"]
        new["components"] = {"schemas": {}}
        for name, parent in (("Input", post["requestBody"]), ("Output", post["responses"]["200"])):
            media = parent["content"]["application/json"]
            new["components"]["schemas"][name] = media["schema"]
            media["schema"] = {"$ref": "#/components/schemas/" + name}
        self.assertEqual(len(verifier.check_breaking_diff(old, new)["breaking_changes"]), 2)
        for invalid in ({"$ref": "#/components/schemas/Output"}, {"$ref": "#/missing"}, {"allOf": []}, None):
            new["components"]["schemas"]["Output"] = invalid
            self.assertEqual(verifier.check_breaking_diff(old, new)["status"], "INCOMPLETE")

    def test_malformed_spec_and_synthetic_summary(self) -> None:
        spec = verifier.example_contract(["sku"], ["id"])
        invalid = copy.deepcopy(spec)
        invalid["paths"]["/orders"]["post"]["response_fields"] = ["id"]
        self.assertEqual(verifier.check_breaking_diff(spec, invalid)["status"], "INCOMPLETE")
        for malformed in (None, {}, {"openapi": "3.1.wrong", "paths": {"/x": {"get": {"operationId": "x"}}}}):
            self.assertFalse(verifier.check_openapi_contract(malformed)["passed"])
            self.assertEqual(verifier.check_breaking_diff(spec, malformed)["status"], "INCOMPLETE")

    def test_compatibility_direction(self) -> None:
        old = verifier.example_contract(["sku"], ["id"])
        post = old["paths"]["/orders"]["post"]
        base = post["requestBody"]["content"]["application/json"]["schema"]["properties"]["sku"]
        base["enum"] = ["a", "b"]
        new = copy.deepcopy(old)
        changed = new["paths"]["/orders"]["post"]
        changed["requestBody"]["content"]["application/json"]["schema"]["properties"]["sku"]["enum"] = ["a"]
        changed["responses"]["200"]["content"]["application/json"]["schema"]["properties"]["id"]["type"] = ["string", "null"]
        self.assertEqual(len(verifier.check_breaking_diff(old, new)["breaking_changes"]), 2)
        self.assertTrue(verifier.check_breaking_diff(new, old)["passed"])
        changed["responses"]["204"] = {"description": "No content"}
        changed["parameters"] = [{"name": "k", "in": "query", "required": True, "schema": {"type": "string"}}]
        self.assertEqual(len(verifier.check_breaking_diff(old, new)["breaking_changes"]), 4)


if __name__ == "__main__":
    unittest.main()
