#!/usr/bin/env python3
"""Deterministic SQL DDL, Indexing, Lock-Safety & PostgreSQL RLS Verifier (L0/L1 offline CLI).

Zero third-party dependencies (Python 3 stdlib only, read-only SQL analysis).
Validates:
  - Lock-safe DDL checks: lock_timeout, CONCURRENTLY indexes, NOT VALID FKs/checks,
    no destructive DROP/RENAME COLUMN without explicit contract flag, no FLOAT money (--check-ddl)
  - PostgreSQL RLS & SECURITY DEFINER hygiene: (SELECT auth.uid()) initPlan caching,
    SET search_path = '' on SECURITY DEFINER functions (--check-rls)
  - Built-in precision & recall self-test probes (--self-test)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SQL_TOKEN = re.compile(
    r"--[^\n]*|/\*.*?\*/|(?P<tag>\$(?:[a-z_]\w*)?\$).*?(?P=tag)|'(?:''|[^'])*'|"
    r"(?P<unsupported>['\x22]|\$|/\*)", re.S | re.I,
)


def statements(sql: str) -> list[str]:
    """Limited lexical profile. Hide literals before splitting statements."""
    def mask(token: re.Match) -> str:
        raw = token.group()
        if token["unsupported"] or raw.count("/*") > 1:
            raise ValueError("Unsupported SQL quoting or nested comment")
        if raw.startswith(("--", "/*")):
            return " "
        if raw == "''" or re.fullmatch(r"'[1-9]\d*(?:ms|s|min)?'", raw):
            return raw
        return " ? "
    return [s.strip() for s in SQL_TOKEN.sub(mask, sql).split(";") if s.strip()]


PLAIN_CREATE_INDEX_RE = re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\s+(?!CONCURRENTLY\b)", re.IGNORECASE)
ADD_FK_WITHOUT_NOT_VALID_RE = re.compile(
    r"\bALTER\s+TABLE\b[^;]*\bADD\s+CONSTRAINT\b[^;]*\bFOREIGN\s+KEY\b(?![^;]*\bNOT\s+VALID\b)",
    re.IGNORECASE | re.DOTALL,
)
DROP_OR_RENAME_COL_RE = re.compile(
    r"\bALTER\s+TABLE\b[^;]*\b(?:DROP\s+COLUMN|RENAME\s+COLUMN|ALTER\s+COLUMN[^;]*\bTYPE\b)",
    re.IGNORECASE | re.DOTALL,
)
FLOAT_MONEY_RE = re.compile(
    r"\b(?:amount|price|balance|total|subtotal|fee|tax|salary|cost)[a-z0-9_]*\s+(?:FLOAT\d?|REAL|DOUBLE\s+PRECISION)\b",
    re.IGNORECASE,
)
SEC_DEFINER_RE = re.compile(r"\bSECURITY\s+DEFINER\b", re.IGNORECASE)
SEARCH_PATH_RE = re.compile(r"\bSET\s+search_path\s*=\s*(?:''|\"\"|pg_catalog\s*,\s*pg_temp)(?!\s*,)", re.IGNORECASE)


def check_ddl(sql_text: str, allow_contract_phase: bool = False, *, runner_transaction: bool = False,
              lock_budget_ms: int | None = None, existing_table: bool = True) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    try:
        parts = statements(sql_text)
    except ValueError as exc:
        return {"passed": False, "status": "INCOMPLETE", "errors": [str(exc)], "warnings": []}
    transaction = runner_transaction
    local = session = False
    checked = 0
    unsupported = []
    if lock_budget_ms is not None and (type(lock_budget_ms) is not int or lock_budget_ms <= 0):
        raise ValueError("lock_budget_ms must be positive")
    for index, part in enumerate(parts, 1):
        if re.match(r"^(BEGIN|START TRANSACTION)\b", part, re.I):
            if transaction:
                errors.append("Unexpected nested transaction")
            transaction = True
        elif re.match(r"^(COMMIT|END|ROLLBACK)\b", part, re.I):
            if runner_transaction:
                errors.append("Unexpected transaction control inside runner")
            transaction = local = False
            session = False  # require fresh evidence after a transaction
        elif re.match(r"^RESET\s+(lock_timeout|ALL)\b", part, re.I):
            session = local = False
        elif re.match(r"SET\s+(?:(?:SESSION|LOCAL)\s+)?lock_timeout\b", part, re.I):
            timeout = re.fullmatch(r"SET\s+(?:(LOCAL|SESSION)\s+)?lock_timeout\s*(?:=|TO)\s*"
                                   r"(?:'[1-9]\d*(?:ms|s|min)?'|[1-9]\d*)", part, re.I)
            if timeout and lock_budget_ms is not None:
                value = re.search(r"([0-9]+)(ms|min|s)?", part, re.I)
                milliseconds = int(value[1]) * {"": 1, "ms": 1, "s": 1000, "min": 60000}[(value[2] or "").lower()]
                if milliseconds > lock_budget_ms:
                    errors.append("lock_timeout exceeds permitted lock budget")
            if not timeout:
                errors.append("Expected positive bounded lock_timeout")
            elif (timeout[1] or "").upper() == "LOCAL":
                local = transaction
            else:
                session = True
        elif re.match(r"(ALTER\s+TABLE|CREATE\s+(?:UNIQUE\s+)?INDEX)\b", part, re.I):
            checked += 1
            if not (local or session):
                errors.append("Missing effective lock_timeout before DDL")
            if transaction and re.search(r"\bINDEX\s+CONCURRENTLY\b", part, re.I):
                errors.append("Concurrent index inside transaction block")
            if re.search(r"\bADD\b.*\b(?:CHECK\s*\(|FOREIGN\s+KEY\b)", part, re.I | re.S):
                if not re.search(r"\bNOT\s+VALID\s*$", part, re.I) or len(re.findall(r"\bADD\b", part, re.I)) > 1:
                    errors.append("Require separate NOT VALID checks and foreign keys")
        elif re.match(r"CREATE\s+TABLE\b", part, re.I):
            checked += 1
        else:
            unsupported.append(f"Unsupported statement {index}")
    if not checked:
        unsupported.append("No supported DDL found")
    if not parts or (transaction and not runner_transaction):
        errors.append("Empty SQL or unclosed transaction")
    sql_text = ";".join(parts)

    if existing_table and PLAIN_CREATE_INDEX_RE.search(sql_text):
        errors.append("Blocking 'CREATE INDEX' detected on existing table; use 'CREATE INDEX CONCURRENTLY' outside a transaction block.")

    if ADD_FK_WITHOUT_NOT_VALID_RE.search(sql_text):
        errors.append(
            "Blocking 'ADD CONSTRAINT ... FOREIGN KEY' without 'NOT VALID' detected (takes SHARE ROW EXCLUSIVE scan). "
            "Use 'ADD CONSTRAINT ... FOREIGN KEY (...) NOT VALID;' followed by 'VALIDATE CONSTRAINT ...;'."
        )

    if not allow_contract_phase and DROP_OR_RENAME_COL_RE.search(sql_text):
        errors.append(
            "Destructive/breaking DDL ('DROP COLUMN', 'RENAME COLUMN', or 'ALTER COLUMN TYPE') detected outside approved Contract phase. "
            "Use Expand -> Backfill -> Switch -> Contract across releases."
        )

    if FLOAT_MONEY_RE.search(sql_text):
        errors.append("Floating-point type (FLOAT/REAL/DOUBLE) used for monetary column; use BIGINT minor units or NUMERIC(18,2).")

    status = "FAIL" if errors else "INCOMPLETE" if unsupported else "PASS"
    return {"check": "sql_ddl_safety", "passed": status == "PASS", "status": status, "errors": errors,
            "warnings": warnings, "unsupported": unsupported, "checked_statements": checked,
            "engine": "PostgreSQL static subset", "runner_transaction": runner_transaction,
            "lock_budget_ms": lock_budget_ms, "existing_table": existing_table,
            "not_measured": ["runtime lock conflicts", "index validity", "session reset", "runner configuration"]}


def check_rls(sql_text: str) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    raw = sql_text
    try:
        parts = statements(raw)
    except ValueError as exc:
        return {"passed": False, "status": "INCOMPLETE", "errors": [str(exc)], "warnings": []}
    sql_text = ";".join(parts)
    if re.search(r"\bCREATE\s+POLICY\b", sql_text, re.IGNORECASE):
        # Detect uncached auth.uid() / auth.jwt() calls not wrapped in (SELECT auth.uid())
        cleaned = re.sub(r"\(\s*SELECT\s+auth\.(?:uid|jwt)\(\)\s*\)", "", sql_text, flags=re.IGNORECASE)
        if re.search(r"\bauth\.(?:uid|jwt)\(\)", cleaned, re.IGNORECASE):
            errors.append(
                "Uncached 'auth.uid()' or 'auth.jwt()' inside RLS policy (re-evaluated per row!). "
                "Wrap as '(SELECT auth.uid())' to enable PostgreSQL InitPlan single-eval caching."
            )
        if not re.search(r"\bTO\s+(?:authenticated|service_role|[a-z0-9_]+)\b", sql_text, re.IGNORECASE):
            warnings.append("Explicitly scope RLS policy with 'TO authenticated' (avoid accidental public/anon evaluation).")

    examined = []
    pending: dict[str, set[str]] = {}
    active = False
    unsupported = []

    def signature(text: str) -> str:
        match = re.search(r"\bFUNCTION\s+([\w.]+)\s*\(([^()]*)\)", text, re.I)
        if not match:
            raise ValueError("Unsupported function signature")
        types = []
        if match[2].strip():
            for arg in match[2].split(","):
                if not re.fullmatch(r"(?:[a-z_]\w*\s+)?(?:\w+\.)?\w+(?:\[\])?", arg.strip(), re.I):
                    raise ValueError("Unsupported function argument")
                types.append(arg.split()[-1])
        return f"{match[1]}({','.join(types)})".lower()

    for part in parts:
        if re.fullmatch(r"BEGIN|START TRANSACTION", part, re.I):
            if active:
                errors.append("Nested transaction")
            active = True
        elif re.fullmatch(r"COMMIT|END|ROLLBACK", part, re.I):
            for name, evidence in pending.items():
                if evidence != {"REVOKE", "GRANT"} or part.upper() == "ROLLBACK":
                    errors.append(f"{name} needs committed PUBLIC revoke and intended role grant")
            pending.clear()
            active = False
        elif SEC_DEFINER_RE.search(part):
            try:
                name = signature(part)
            except ValueError as exc:
                unsupported.append(str(exc))
                continue
            examined.append(name)
            if not SEARCH_PATH_RE.search(part) or len(re.findall(r"\bsearch_path\b", part, re.I)) != 1:
                errors.append(f"{name} missing safe search_path")
            if not active:
                errors.append(f"{name} needs atomic privilege deployment")
            pending[name] = set()
        elif re.match(r"(?:REVOKE|GRANT)\b.*?\bON\s+FUNCTION\b", part, re.I | re.S):
            try:
                name = signature(part)
            except ValueError as exc:
                unsupported.append(str(exc))
                continue
            if name not in pending:
                unsupported.append(f"{name} unmatched privilege change")
            elif re.fullmatch(r"REVOKE\s+(?:ALL(?:\s+PRIVILEGES)?|EXECUTE)\s+ON\s+FUNCTION\s+[^()]+\([^()]*\)\s+FROM\s+PUBLIC", part, re.I):
                pending[name].add("REVOKE")
            elif re.fullmatch(r"GRANT\s+EXECUTE\s+ON\s+FUNCTION\s+[^()]+\([^()]*\)\s+TO\s+(?!PUBLIC\b)\w+", part, re.I):
                pending[name].add("GRANT")
            else:
                errors.append(f"{name} unexpected privilege change")
    if active:
        errors.append("Unclosed transaction")
    if not examined and not re.search(r"\bCREATE\s+POLICY\b", sql_text, re.I):
        unsupported.append("No supported function or policy")
    status = "FAIL" if errors else "INCOMPLETE" if unsupported else "PASS"
    return {"check": "postgres_rls_security", "passed": status == "PASS", "status": status, "errors": errors,
            "warnings": warnings, "unsupported": unsupported, "functions": examined,
            "not_measured": ["effective ACL", "intended grantee", "effective role", "ENABLE/FORCE", "pool reuse", "runtime isolation"]}


def run_self_test() -> dict[str, Any]:
    probes: list[tuple[str, bool]] = []

    # PRECISION-1: Lock-safe online DDL with lock_timeout, CONCURRENTLY, NOT VALID + VALIDATE passes
    r1 = check_ddl(
        """
        SET lock_timeout = '3s';
        CREATE INDEX CONCURRENTLY idx_orders_tenant_cust ON orders (tenant_id, customer_id);
        ALTER TABLE orders ADD CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES customers(id) NOT VALID;
        ALTER TABLE orders VALIDATE CONSTRAINT fk_orders_customer;
        """
    )
    probes.append(("PRECISION-1: Lock-safe CONCURRENTLY index & NOT VALID FK pass", r1["passed"] is True and len(r1["warnings"]) == 0))

    # RECALL-1: Blocking CREATE INDEX and unvalidated FOREIGN KEY rejected
    r2 = check_ddl(
        """
        CREATE INDEX idx_orders_cust ON orders (customer_id);
        ALTER TABLE orders ADD CONSTRAINT fk_orders_cust FOREIGN KEY (customer_id) REFERENCES customers(id);
        """
    )
    probes.append(("RECALL-1: Blocking CREATE INDEX & immediate FK scan rejected", r2["passed"] is False and len(r2["errors"]) >= 2))

    # RECALL-2: Destructive DROP COLUMN / RENAME COLUMN blocked outside Contract phase
    r3 = check_ddl("ALTER TABLE orders DROP COLUMN legacy_total;")
    probes.append(("RECALL-2: Unapproved DROP COLUMN rejected outside Contract phase", r3["passed"] is False))

    # PRECISION-2: DROP COLUMN allowed ONLY when explicit allow_contract_phase=True
    r4 = check_ddl("SET lock_timeout = '2s'; ALTER TABLE orders DROP COLUMN legacy_total;", allow_contract_phase=True)
    probes.append(("PRECISION-2: Contract-phase DROP COLUMN with lock_timeout passes when authorized", r4["passed"] is True))

    # RECALL-3: FLOAT monetary column rejected
    r5 = check_ddl("CREATE TABLE invoices (id UUID PRIMARY KEY, total_amount DOUBLE PRECISION NOT NULL);")
    probes.append(("RECALL-3: DOUBLE PRECISION money column rejected", r5["passed"] is False))

    # PRECISION-3: Cached (SELECT auth.uid()) RLS + hardened SECURITY DEFINER passes
    r6 = check_rls(
        """
        CREATE POLICY tenant_isolation ON orders FOR SELECT TO authenticated
          USING (tenant_id = (SELECT auth.uid()));
        BEGIN;
        CREATE FUNCTION get_tenant_role() RETURNS TEXT LANGUAGE sql SECURITY DEFINER SET search_path = '' AS $$ SELECT 'viewer'; $$;
        REVOKE ALL ON FUNCTION get_tenant_role() FROM PUBLIC;
        GRANT EXECUTE ON FUNCTION get_tenant_role() TO authenticated;
        COMMIT;
        """
    )
    probes.append(("PRECISION-3: Cached (SELECT auth.uid()) RLS & hardened SECURITY DEFINER pass", r6["passed"] is True))

    # RECALL-4: Raw auth.uid() in RLS & SECURITY DEFINER without search_path rejected
    r7 = check_rls(
        """
        CREATE POLICY bad_rls ON orders FOR SELECT USING (user_id = auth.uid());
        CREATE FUNCTION bad_fn() RETURNS VOID LANGUAGE plpgsql SECURITY DEFINER AS $$ BEGIN END; $$;
        """
    )
    probes.append(("RECALL-4: Uncached auth.uid() & unhardened SECURITY DEFINER rejected", r7["passed"] is False and len(r7["errors"]) >= 2))

    passed = sum(1 for _, ok in probes if ok)
    return {
        "tool": "sql_migration_safety_verifier.py",
        "total_probes": len(probes),
        "passed": passed,
        "failed": len(probes) - passed,
        "all_passed": passed == len(probes),
        "results": [{"probe": n, "passed": ok} for n, ok in probes],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline SQL DDL Lock-Safety, Money Precision & Postgres RLS Verifier")
    parser.add_argument("--self-test", action="store_true", help="Run built-in precision & recall probes")
    parser.add_argument("--check-ddl", metavar="PATH", help="Inspect SQL migration file for lock/breaking/money hazards")
    parser.add_argument("--allow-contract-phase", action="store_true", help="Permit Contract-phase DROP/RENAME DDL")
    parser.add_argument("--runner-transaction", action="store_true")
    parser.add_argument("--new-table", action="store_true", help="Scope to indexes on a new table only")
    parser.add_argument("--lock-budget-ms", type=int)
    parser.add_argument("--check-rls", metavar="PATH", help="Inspect SQL file for Postgres RLS & SECURITY DEFINER safety")
    args = parser.parse_args(argv)

    if args.self_test:
        res = run_self_test()
        print(json.dumps(res, indent=2))
        return 0 if res["all_passed"] else 1
    if args.check_ddl:
        sql = Path(args.check_ddl).read_text(encoding="utf-8")
        if args.lock_budget_ms is not None and args.lock_budget_ms < 1:
            parser.error("--lock-budget-ms must be positive")
        res = check_ddl(sql, allow_contract_phase=args.allow_contract_phase, runner_transaction=args.runner_transaction,
                        lock_budget_ms=args.lock_budget_ms, existing_table=not args.new_table)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.check_rls:
        sql = Path(args.check_rls).read_text(encoding="utf-8")
        res = check_rls(sql)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
