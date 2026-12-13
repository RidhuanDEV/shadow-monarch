# 06 — Ephemeral Test Containers, Leak-Free Teardown & Execution Approval Boundaries

## 1. Purpose & Activation Conditions
Run realistic database/Redis/broker integration suites with **singleton ephemeral Docker containers**, guaranteed **`try / finally` (`trap EXIT`) teardown** leaving zero orphan containers/volumes/images/processes, and strict adherence to **`L1` vs `L2`/`L3` execution approval boundaries**. Activate whenever configuring DB-backed test harnesses, Testcontainers, Docker Compose test stacks, or local mock/dev servers for tests.

## 2. Prerequisites
- Docker engine available locally or in CI for real-engine integration testing.
- Awareness of `shadow-quality/scripts/shadow_gate.py --check-docker-leaks` and `shadow-monarch/scripts/resource_cleanup.py`.

## 3. Technical Principles & Constraints
- **One Ephemeral Container Per Suite — NEVER One Container Per Test File:** Booting 18 separate Postgres/MariaDB containers across 18 test files wastes gigabytes of RAM, slows suites by 10x, and multiplies teardown leak risk. Start **1** shared ephemeral DB container per test run (on a dynamically allocated loopback port `127.0.0.1:0`), run migrations once, and isolate individual tests via `BEGIN ... SAVEPOINT ... ROLLBACK` or fast per-worker schemas (`test_worker_1`, `test_worker_2`).
- **Mandatory Ephemeral Container Metadata & Cleanup:**
  - Always pass **`--rm`** AND **`--label shadow.ephemeral=true`** on every `docker run` test/migration container.
  - Always wrap execution in **`try / finally`** (PowerShell / Python / JS `afterAll`) or **`trap '...' EXIT`** (Bash/POSIX) calling `docker rm -f -v <name>` (or `docker compose -p <project>-test down -v --rmi local --remove-orphans`).
  - If a suite builds a temporary test image (`docker build -t <app>-test:temp`), explicitly delete it in `finally` (`docker image rm -f <app>-test:temp`).
- **Ownership-Safe Process Teardown (Zero Blanket Kills!):** If a test harness starts an HTTP server, worker, or mock server, capture its exact spawned child `PID` / `server.close()` handle and close it in `finally`/`afterAll`. **NEVER** run blanket kills (`taskkill /IM node.exe /F`, `pkill -f python`) that destroy sibling projects' dev servers or active host/MCP sessions!
- **Intent & Approval Boundaries (`L1` vs `L2`/`L3`):**
  - Scoped unit/integration tests on local/sandbox targets = **`L1_SAFE_VERIFICATION`** (auto-allowed in task scope).
  - Unrequested broad repo E2E suites (`/shadow-browser`) or extra dependency installations = **`L2_SCOPE_EXPANSION`** (requires explicit approval).
  - Load/stress/soak testing (`/shadow-perf`) or unbounded fuzzing = **`L3_RESOURCE_INTENSIVE`** (requires explicit approval).
  - Touching staging/production databases or shared non-ephemeral infrastructure = **`L4_HIGH_IMPACT`** (strictly prohibited during unit/integration tests!).

## 4. Architecture & Implementation

### Native exit handling

Use the [PowerShell harness](../scripts/Invoke-OwnedSuite.ps1) after provisioning with a bounded, approved runner. At creation, record a unique run ID, unique resource identifiers by type and exact ownership labels. Pass the ID-to-run mapping in Ledger. Reject missing or mixed ownership. Independently check the live ownership label before each scoped cleanup operation. Match each resource to an authoritative post-cleanup inventory. A failed lookup, missing daemon or absent evidence cannot certify removal. Run the harness under a wall-clock watchdog and bound each native command independently.

```powershell
# Adapter variables come from the suite owner. Ready, Suite and Cleanup return one native exit code.
. ./shadow-test/scripts/Invoke-OwnedSuite.ps1
$result = Invoke-OwnedSuite -RunId $RunId -Ledger $Ledger -Ready $ProbeDatabase -Suite {
    Invoke-NativeStatus -Command npm -Arguments @('run','test:integration')
} -Cleanup $CleanupOwned -VerifyAbsent $VerifyOwnedAbsent
$result | ConvertTo-Json -Depth 5
exit $result.ExitCode
```

VerifyAbsent returns one boolean per ID, including containers, volumes, images and networks. The primary suite failure survives secondary cleanup errors. See [offline fixture](../tests/test_owned_suite.ps1).

| Profile | Required evidence | Out of scope |
|---|---|---|
| fast_behavior | Isolated fixture, transaction rollback, optional disposable speed settings | Crash durability and real commit visibility |
| real_commit_concurrency | Independent connections, explicit commits and observed interleavings | Crash recovery |
| crash_durability | Matching storage and durability settings, named fault and recovery observations | Any untested fault mode |

## 5. Platform/Vendor Variations
- **Testcontainers (Node / Python / Java / Go / .NET):** Uses Ryuk reaper sidecar to clean up containers automatically, AND still bind containers to a single suite lifecycle (`globalSetup` / `conftest` session-scoped fixture) + explicit `container.stop({ removeVolumes: true })` in `globalTeardown` because Windows/restricted CI environments sometimes disable Ryuk!
- **PostgreSQL fast_behavior ONLY:** Mount `tmpfs` (`--tmpfs /var/lib/postgresql/data:rw,size=512m`) and pass `-c fsync=off -c synchronous_commit=off -c full_page_writes=off` **strictly on ephemeral disposable test containers** (NEVER in production!) — speeds up integration tests 3–5x and prevents SSD wear.
- **Database Safety Guardrail:** Always assert in test bootstrap that `DATABASE_URL` points to `127.0.0.1`/`localhost` AND database name ends with `_test` (abort immediately with non-zero exit if pointed at a staging/prod hostname!).

## 6. Decision Matrix & Trade-Offs

| Isolation Pattern | Speed | Parallel Worker Safety | Leak Risk If Crashed | Recommendation |
| :--- | :--- | :--- | :--- | :--- |
| **1 Container Per Test File** | Slow (`30–90s`) | High | **High** (18x containers) | Avoid |
| **1 Ephemeral Container + `SAVEPOINT` Rollback** | Very Fast (`< 3s` boot) | High (1 TX/test) | **Zero** with `--rm` + `finally` | **Default** for single-connection suites |
| **1 Ephemeral Container + Per-Worker Schema** | Fast | **Highest** (supports multi-TX tests!) | **Zero** with `--rm` + `finally` | Best when testing real `COMMIT` + concurrent pool locks |
| **Shared Persistent Dev DB** | Fast | **BROKEN** (pollutes dev data) | High data corruption | **NEVER** |

## 7. Real Production Scenario
A developer's CI runner ran out of disk space every 3 days with `No space left on device`. Investigation showed `docker ps -a` and `docker volume ls` held 140 exited `app-test-mariadb-*` containers and 65GB of anonymous volumes because test failures exited before reaching the final `docker rm` line (no `try/finally` or `--rm`). Moving to a single suite-scoped container with `--rm --label shadow.ephemeral=true`, `try/finally` (`docker rm -f -v`), and gating with `shadow_gate.py --check-docker-leaks` dropped leftover containers/volumes permanently to `0` and cut test wall time from 115s to 18s.

## 8. Failure Modes & Edge Cases
- **WRONG:** Placing `docker rm -f test-db` at the bottom of a script without `try / finally` or `trap EXIT` (whenever any test fails, cleanup is skipped!).
  **RIGHT:** Always wrap container & server teardown in `finally` / `trap EXIT` / `afterAll` AND pass `--rm --label shadow.ephemeral=true`.
- **WRONG:** Binding an ephemeral test container to `0.0.0.0:5432` (conflicts with developer's local Postgres and exposes test DB on LAN!).
  **RIGHT:** Always bind strictly to `127.0.0.1:0:5432` (random ephemeral loopback port).
- **WRONG:** Running `taskkill /IM node.exe /F` inside a test cleanup script to kill a lingering mock server.
  **RIGHT:** Store the spawned server reference or exact child PID (`server.close()` / `resource_cleanup.py --cleanup-owned`) and close ONLY owned resources.

## 9. Testing & Verification
- Run `python shadow-test/scripts/suite_hygiene_verifier.py --check-test-suite manifest.json` to audit Docker harness scripts for `--rm`, `shadow.ephemeral=true`, and guaranteed teardown.
- After running any Docker-backed test suite, run `python shadow-quality/scripts/shadow_gate.py --repo . --check-docker-leaks` for its reported scope, then verify the complete run ledger independently. NOT_RUN cannot prove cleanup.

## 10. Operational Considerations
- Verify safety guardrails reject non-local `TEST_DATABASE_URL` hosts before running `DROP SCHEMA` or `TRUNCATE` (defense in depth against accidental staging/prod wipes).
- Document exact test environment requirements and teardown commands in the repository `README.md` / `AGENTS.md`.

## 11. Authoritative References
- Docker Official Documentation — *Container Cleanup (`--rm`, `--volumes`), Compose `--rmi local --remove-orphans`*.
- Testcontainers Documentation — *Singleton Container Pattern & Reusable Ryuk Cleanup*.
- Shadow Quality Gate — `shadow-quality/scripts/shadow_gate.py --check-docker-leaks`.

## 12. Limitations & When NOT to Use
- Do NOT spin up Docker containers for pure domain logic unit tests (pricing math, parsers, validators) — keep pure unit tests sub-second with zero container overhead!
- Do NOT use `fsync=off` or `tmpfs` tuning on any persistent or staging database — strictly disposable local/CI test containers only.
