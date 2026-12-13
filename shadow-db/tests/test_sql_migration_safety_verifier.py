import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import sql_migration_safety_verifier as verifier  # noqa: E402


class SqlMigrationSafetyVerifierTests(unittest.TestCase):
    def test_self_test_probes(self) -> None:
        res = verifier.run_self_test()
        self.assertTrue(res["all_passed"], f"Self-test failures: {res}")
        self.assertEqual(res["total_probes"], 7)

    def test_alter_column_type_blocked_outside_contract_phase(self) -> None:
        res = verifier.check_ddl("SET lock_timeout = '2s'; ALTER TABLE users ALTER COLUMN phone TYPE VARCHAR(32);")
        self.assertFalse(res["passed"])
        self.assertTrue(any("ALTER COLUMN TYPE" in e for e in res["errors"]))

    def test_timeout_and_runner(self) -> None:
        index = "CREATE INDEX CONCURRENTLY i ON t(x);"
        self.assertTrue(verifier.check_ddl("SET lock_timeout='2s'; " + index)["passed"])
        for sql in ("BEGIN; SET LOCAL lock_timeout='3s'; " + index + " COMMIT;",
                    "SET LOCAL lock_timeout='1s'; " + index, "SET lock_timeout='0'; " + index,
                    "SET lock_timeout='1s'; ALTER TABLE t ADD CONSTRAINT c CHECK (x>0);"):
            self.assertFalse(verifier.check_ddl(sql)["passed"])

    def test_one_hardened_function_cannot_cover_another(self) -> None:
        good = "CREATE FUNCTION ok() RETURNS int SECURITY DEFINER SET search_path='' AS $$SELECT 1$$ LANGUAGE sql;"
        bad = "CREATE FUNCTION bad() RETURNS int SECURITY DEFINER AS $$ SELECT 2; -- SET search_path=''\n$$ LANGUAGE sql;"
        acl = "REVOKE ALL ON FUNCTION ok() FROM PUBLIC; GRANT EXECUTE ON FUNCTION ok() TO staff;"
        self.assertFalse(verifier.check_rls(good)["passed"])
        self.assertTrue(verifier.check_rls("BEGIN;" + good + acl + "COMMIT;")["passed"])
        for wrong in (acl.replace("ok()", "ok(text)"), acl.replace("staff", "PUBLIC"), "",
                      acl.replace("FROM PUBLIC", "FROM staff")):
            self.assertFalse(verifier.check_rls("BEGIN;" + good + wrong + "COMMIT;")["passed"])
        result = verifier.check_rls("BEGIN;" + good + acl + bad + "COMMIT;")
        self.assertFalse(result["passed"])
        self.assertIn("bad()", result["errors"][0])

    def test_runner_and_lock_budget(self) -> None:
        sql = "SET lock_timeout='2s'; CREATE INDEX CONCURRENTLY i ON t(x);"
        self.assertTrue(verifier.check_ddl(sql, lock_budget_ms=2000)["passed"])
        self.assertFalse(verifier.check_ddl(sql, lock_budget_ms=1999)["passed"])
        self.assertFalse(verifier.check_ddl(sql, runner_transaction=True)["passed"])
        plain = sql.replace("CONCURRENTLY", "")
        self.assertTrue(verifier.check_ddl(plain, existing_table=False)["passed"])
        self.assertFalse(verifier.check_ddl(plain)["passed"])
        self.assertEqual(verifier.check_ddl("SELECT 1;")["status"], "INCOMPLETE")

    def test_raw_auth_jwt_inside_rls_rejected(self) -> None:
        res = verifier.check_rls("CREATE POLICY p ON items FOR SELECT TO authenticated USING (org_id = auth.jwt()->>'org_id');")
        self.assertFalse(res["passed"])


if __name__ == "__main__":
    unittest.main()
