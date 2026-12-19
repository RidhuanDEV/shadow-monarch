---
name: shadow-db
description: "Use when inspecting databases, query plans, EXPLAIN, indexes, RLS, ERDs, or PgBouncer. Not for app data backfills (/shadow-data)."
---

# Shadow DB (`/shadow-db`) — Multi-Engine Database Engineering, Inspection & SQL Tuning

Use this skill whenever the **Monarch** inspects live databases via **`shadow_db` MCP**, diagnoses `EXPLAIN (ANALYZE, BUFFERS)` query plans, MVCC/deadlocks, or connection-pool saturation, hardens PostgreSQL/Supabase RLS & `SECURITY DEFINER` RPCs, generates ERDs/schema diffs, or drafts cross-DB Data Warehouse / Pentaho PDI (`.ktr`/`.kjb`) ETL pipelines.

## 1. Supported Engines & `shadow_db` MCP Capabilities

Auto-detected from `.env` / DSN: **PostgreSQL** (Supabase/Neon/TimescaleDB/CockroachDB/Redshift), **MySQL / MariaDB / TiDB**, **Microsoft SQL Server / Azure SQL**, **MongoDB**, and **SQLite**.
- **`inspect_database_schema` & `run_readonly_query`:** Strictly read-only by default (`SELECT`, `EXPLAIN`, `SHOW`, `PRAGMA`). Unknown DB hosts fail closed (`BLOCKED_UNKNOWN_ENVIRONMENT`); any DDL/data mutation or staging/prod access is **`L4_HIGH_IMPACT`** requiring explicit Monarch approval.
- **`generate_dbml_and_erd` & `compare_database_schemas`:** Generates `docs/db/schema.dbml` + `docs/db/ERD.md` and detects cross-environment schema drift.
- **`generate_cross_db_etl_and_warehouse`:** Produces 6 **draft** artifacts under `docs/db/etl/` (`01_target_ddl`, `02_star_schema_warehouse`, `03_etl_migration_blueprint`, `04_pentaho_sync_transformation.ktr`, `05_pentaho_master_job.kjb`, `06_cron_and_airflow_orchestrator.py`). File generation alone does **NOT** verify execution — independently verify target precision (`DECIMAL`/`TIMESTAMPTZ`), DDL syntax, checkpoint restartability, and source-to-target reconciliation!

## 2. Core Database Engineering Non-Negotiables

1. **Precision & Relational Integrity:** Store currency as `BIGINT` minor units or `NUMERIC(19,4)` (never `FLOAT`), instants as UTC `TIMESTAMPTZ`, soft-delete uniqueness via partial indexes (`WHERE deleted_at IS NULL`), and index every referencing FK column.
2. **Lock-Safe DDL & Deadlock Hygiene:** For existing PostgreSQL tables set a scoped `lock_timeout` within the deployment budget, use `CREATE INDEX CONCURRENTLY` outside runner transactions, add FKs/checks with `NOT VALID` + `VALIDATE CONSTRAINT`, acquire multi-row locks in deterministic `ORDER BY id ASC FOR UPDATE` order, and keep external network I/O outside DB transactions.
3. **Measure First (`EXPLAIN (ANALYZE, BUFFERS)`):** Order composite B-tree columns `Equality (tenant_id first) -> Sort -> Range`, keep predicates SARGable, and verify InitPlan caching **`(SELECT auth.uid())`** + **`SET search_path = ''`** on `SECURITY DEFINER` functions.
4. **Pooling, Autovacuum & Replicas:** Multiplex pods via `PgBouncer` (`pool_mode = transaction` + **`SET LOCAL`** for tenant context — never session `SET`), tune per-table autovacuum on high-churn queues, and pin read-after-write queries to primary.

## Habits to drop

Each row is a default that looks reasonable and fails. The last column opens the module with the evidence and the code.

| Default habit | Do this instead | Open |
| :--- | :--- | :--- |
| Money as `FLOAT`/`DOUBLE`, comma-separated IDs in a `TEXT` column, or no `FOREIGN KEY` | Use normalized relations, `BIGINT`/`NUMERIC` money, `CHECK` constraints and indexed `FOREIGN KEY`s inside the database | [01](references/01-relational-design-and-integrity-invariants.md) |
| `JSONB` as a dumping ground for `orders`, `line_items` and `payments` | Keep core entities in relational columns; use `JSONB` with an explicit `schema_version` only for sparse or polymorphic metadata | [01](references/01-relational-design-and-integrity-invariants.md) |
| An external HTTP call to Stripe or Midtrans between `BEGIN;` and `COMMIT;` | Commit a `PENDING` row plus an outbox row in under 10ms, make the call outside any transaction, then finalize in a second short transaction | [02](references/02-transactions-isolation-and-lock-diagnostics.md) |
| `SERIALIZABLE` transactions with no retry | Retry with bounded exponential jitter (`<= 3–5` attempts) on `40001` (serialization failure) and `40P01` (deadlock) | [02](references/02-transactions-isolation-and-lock-diagnostics.md) |
| Twelve single-column indexes, one per column | Consolidate into 3–5 composite or partial indexes checked against the slowest queries in `pg_stat_statements` | [03](references/03-query-explain-and-indexing-strategy.md) |
| `CREATE INDEX` inside the ORM migration transaction | Turn transaction wrapping off for `CREATE INDEX CONCURRENTLY` migrations, and check `pg_index.indisvalid` if a concurrent build fails | [03](references/03-query-explain-and-indexing-strategy.md) |
| The web app connecting as the `postgres` superuser, or as a table owner without `FORCE ROW LEVEL SECURITY` | Run the app as a dedicated `NOBYPASSRLS` role (`app_runtime`) and test RLS with `SET LOCAL ROLE app_runtime` | [04](references/04-postgres-rls-and-security-definer.md) |
| A correlated subquery in an RLS `USING` clause with no cached helper and no index | Index every policy and join key, and confirm `InitPlan` and `Index Scan` in `EXPLAIN (ANALYZE, BUFFERS)` | [04](references/04-postgres-rls-and-security-definer.md) |
| Fixing `too many clients` by raising `max_connections = 3000` | Keep `max_connections` modest (`100–300`) and multiplex clients through `PgBouncer` in `transaction` mode | [05](references/05-connection-pooling-partitioning-and-replicas.md) |
| Creating next month's partition by hand | Automate it with `pg_partman` or a scheduled job three months ahead, keep a `DEFAULT` partition, and alert when fewer than two future partitions exist | [05](references/05-connection-pooling-partitioning-and-replicas.md) |
| Calling generated `docs/db/etl/*.sql` or `.ktr` files a working ETL | Label them `DRAFT` until syntax, restart and checksum reconciliation have run with an observed `PASS` | [06](references/06-backup-pitr-schema-diff-and-dw-etl.md) |
| Leaving an ephemeral Postgres test container running after a check | Start it with `--rm --label shadow.ephemeral=true` and tear it down in `try/finally` | [06](references/06-backup-pitr-schema-diff-and-dw-etl.md) |

## 3. Deterministic Verification CLI & Scenario Benchmarks

Run offline checks (`L0`/`L1`, read-only SQL analysis) before claiming `VERIFIED-LOCAL`:
Paths in these commands start at the skills folder. From a project, put that folder in front, for example `python "<skills>/shadow-db/scripts/..."`, and keep data paths relative to the project.

```powershell
python "shadow-db/scripts/sql_migration_safety_verifier.py" --self-test
python "shadow-db/scripts/sql_migration_safety_verifier.py" --check-ddl path/to/migration.sql
python "shadow-db/scripts/sql_migration_safety_verifier.py" --check-rls path/to/rls_policies.sql
python -m unittest discover -s "shadow-db/tests" -v
```
Graded specialist scenarios live in [evaluations.md](evaluations.md) (8 scenarios covering blocking FK outages, per-row RLS `auth.uid()` slowdowns, `SECURITY DEFINER` `search_path` hijack, `PgBouncer` exhaustion, deadlocks, unknown-host `L4` blocking, and honest ETL verification).

## Reference Guide

Load **only** the 1–2 modules matching the active subtask (never load all 6 at once):

| Task / Scenario | Tier | Load Reference |
| :--- | :--- | :--- |
| Relational schema design, `BIGINT`/`NUMERIC` money, UTC `TIMESTAMPTZ`, soft-delete partial unique & FK indexes | CORE | [references/01-relational-design-and-integrity-invariants.md](references/01-relational-design-and-integrity-invariants.md) |
| MVCC isolation (`40001`/`40P01`), deterministic lock ordering, `pg_locks` diagnostics & `lock_timeout` | CORE | [references/02-transactions-isolation-and-lock-diagnostics.md](references/02-transactions-isolation-and-lock-diagnostics.md) |
| `EXPLAIN (ANALYZE, BUFFERS)`, composite equality->sort->range ordering, partial/covering/GIN/BRIN & `CONCURRENTLY` | CORE | [references/03-query-explain-and-indexing-strategy.md](references/03-query-explain-and-indexing-strategy.md) |
| PostgreSQL / Supabase RLS (`(SELECT auth.uid())` InitPlan, `SET LOCAL`) & hardened `SECURITY DEFINER` | ADVANCED | [references/04-postgres-rls-and-security-definer.md](references/04-postgres-rls-and-security-definer.md) |
| Multi-engine choice, `PgBouncer` transaction pooling, autovacuum tuning, range partitioning & replica lag | ADVANCED | [references/05-connection-pooling-partitioning-and-replicas.md](references/05-connection-pooling-partitioning-and-replicas.md) |
| `shadow_db` MCP read-only inspection, schema diff, PITR restore drills & verified Star Schema / Pentaho DW ETL | OPERATIONAL | [references/06-backup-pitr-schema-diff-and-dw-etl.md](references/06-backup-pitr-schema-diff-and-dw-etl.md) |
| Postgres query, index, connection and schema rules from Supabase (borrowed, MIT); useful on any Postgres | BORROWED | [references/external-upstreams/supabase-postgres-best-practices/SKILL.md](references/external-upstreams/supabase-postgres-best-practices/SKILL.md) |

**Borrowed pack: our rules win.** It grants no database access: read-only inspection stays the default, schema or data changes need approval, and Supabase-only advice applies only to Supabase. Verify a rule against the installed Postgres version and an `EXPLAIN` before applying it.
