---
name: shadow-quality
description: "Use when running typecheck/lint, checking code quality, complexity, architectural drift, or the deterministic shadow_gate.py."
---

# Shadow Quality (`/shadow-quality`) — Static Analysis, Architecture Conformance & Code Review Gate

Use this skill during development or at **SDLC Stage 4 (Verification Gate)** to verify that the codebase meets strict production quality standards before entering Pre-UAT or Release.

---

## 0. Review Output Contract (applies to every review, before the checks below)

1. **Read-only:** a review is `L0_READ_ONLY`. Make zero edits, and say so.
2. **Scope triage first:** split the change into (a) the requested fix, (b) unrelated formatting, (c) dependency or architecture swaps. Approve (a) on its own merits; ask for (b) as a separate formatting-only PR; block (c) as `UNSOLICITED_ORM_HTTP_CLIENT` / `UNEXPECTED_ARCHITECTURAL_LAYER` unless an ADR or the owner approved it, because it changes error handling, interceptors, retries, timeouts and bundle size outside the task.
3. **Anchor every finding:** each finding gives `path:line` from the diff, severity, impact and a concrete fix. If the diff is not available, write the anchor as `<path>:<line>` and ask for the diff. Never present an unanchored finding as verified.
4. **Verdict:** end with `APPROVE`, `REQUEST_CHANGES` or `BLOCK`, plus the checks you ran or did not run (`PASS | FAIL | NOT_RUN`).

## 1. The 7 Mandatory Quality Checks

### 1. Strict Compiler & Type Safety Gate (`0 Errors`, `0 Warnings`)
- **TypeScript**: Verify `tsc --noEmit` passes with zero errors, zero `any`, zero `as Type` / `<Type>` / `!` typecasting, and no production compiler suppressions.
- **Python**: Verify `ruff check .` and `mypy` / `pyright` pass cleanly.
- **Go / Rust / Java / PHP / .NET**: Verify native compiler and static analyzers (`golangci-lint`, `cargo clippy`, `phpstan`) report zero issues.

### 2. Dead Code & Orphan Artifact Elimination
Scan modified modules and clean up:
- Unused imports, variables, helper functions, and unreferenced DTOs/types/interfaces.
- Orphan frontend components, unused props/state variables, and obsolete CSS classes.
- Commented-out code blocks and debug statements (`console.log`, `print()`, `var_dump()`, `dd()`).

### 3. Cyclomatic & Cognitive Complexity Control
- Functions exceeding ~40–50 lines or nesting deeper than 3 levels (`if -> for -> if -> try`) must be refactored using **guard clauses (early returns)** and small, pure domain helper functions.
- Eliminate copy-pasted validation or mapping logic across controllers/services by extracting shared, typed utilities.

### 4. Architecture Layer Conformance & Fitness Rules
Verify strict directional dependencies and architectural fitness checks:
- **Controllers / UI Components** -> call **Services / Use Cases** (never raw SQL/ORM queries inside controllers or React components).
- **Services** -> enforce business rules and transactions, calling **Repositories / Adapters**.
- **Cross-Module Isolation**: Module A must not import internal repository files of Module B.
- **Forbidden Dependency & Change-Risk Scoring**: Reject circular package imports, unapproved cross-domain table joins, and schema/output drift; emit structured check statuses (`PASS | FAIL | NOT_RUN | BLOCKED | NOT_APPLICABLE`) with exact `command` and `exit_code` proof.

### 5. Contract Synchronization Check
- Verify that every backend route parameter, request DTO, and response shape matches `openapi.yaml`, `postman_collection.json` (`/shadow-api`), and frontend consumer types (`100%` parity).

### 6. Architecture & Convention Drift Gate (Brownfield Codebase Intelligence)
For brownfield codebases, run the unified deterministic quality, drift & Docker leak gate before completing the task:
Paths in these commands start at the skills folder. From a project, put that folder in front, for example `python "<skills>/shadow-quality/scripts/..."`, and keep data paths relative to the project.

```powershell
python "shadow-quality/scripts/shadow_gate.py" --repo . --check-docker-leaks
# For a job with a trusted provisioning ledger, preview the owned containers:
python "shadow-quality/scripts/shadow_gate.py" --repo . --check-docker-leaks --docker-run-id $jobId --docker-ledger $ledger
# With explicit cleanup authorization, repeat with --cleanup-docker-leaks in place of --check-docker-leaks.
# Or run convention drift standalone:
python "shadow-quality/scripts/codebase_intelligence.py" audit-drift --repo-dir . [--changed-files ...]
```
A bare check reports Docker as NOT_RUN. For a measured container check, the provisioning job records a version-1 JSON ledger with `repo` (canonical absolute repo path using forward slashes), `run_id`, and `container_ids` (full IDs). Label provisioned containers with `shadow.repo`, `shadow.run` and `shadow.ephemeral=true`. Protect the ledger from untrusted repo inputs. Preview uses IDs plus labels; cleanup rechecks identity and terminal state. Keep volumes and images under the provisioning job's separate lifecycle. A missing ledger cannot establish zero leaks.

Review the following violation categories:
- `DOCKER_TEST_MISSING_CLEANUP` / `DOCKER_TEST_IMAGE_MISSING_CLEANUP` / `DOCKER_EPHEMERAL_CONTAINER_LEAK`: Test, migration-verification, or restore-drill scripts running `docker run` without `--rm` + `docker rm -f -v`, running `docker compose up` without `down -v --rmi local --remove-orphans`, building temporary test images without removing them, or leaving exited `*-test-*` / `*-migration-verification*` containers in Docker.
- `UNEXPECTED_ARCHITECTURAL_LAYER`: Unsolicited new folder/layer (e.g. `domain/` or `usecases/` in simple MVC apps).
- `MODULE_SYSTEM_DRIFT`: CommonJS `require` vs ESM `import` mismatch with package convention.
- `TYPESCRIPT_IN_JS_PROJECT`: TypeScript syntax/extensions introduced into a plain JavaScript project.
- `DIRECT_DB_ACCESS_IN_CONTROLLER`: Bypassing established repository or service layers with direct DB calls.
- `INCONSISTENT_NAMING`: Deviating from dominant file/function naming conventions without justification.
- `UNSOLICITED_STATE_STORE`: Introducing a competing client state library (e.g. Redux when Zustand exists).
- `UNSOLICITED_ORM_HTTP_CLIENT`: Introducing competing database access or HTTP libraries.
- `SECURITY_EXCEPTION_SQL_INJECTION`: **Level 1 Safety Override** (CRITICAL, blocking) — DML text built dynamically (f-string, `+`, `%`, `.format`) passed to `execute` **without bound parameters**, so values are interpolated into SQL. Python is checked by AST; JS/TS/PHP by the legacy concatenation pattern. Security always overrides legacy habits; convert to parameterized queries while preserving naming and structure.
- `SECURITY_REVIEW_DYNAMIC_SQL` (MEDIUM, non-blocking): dynamic DML text whose values still travel as bound parameters (constant fragments, `IN (%s, ...)` placeholders, whitelisted identifiers). Confirm nothing user-controlled is interpolated; DDL identifiers are not flagged.

**Enforce the Minimal Change Policy**:
- Zero unrelated refactoring or code cleanup in files outside the task scope.
- Zero unsolicited architectural or dependency migrations.
- Zero reformatting or whitespace tampering on untouched lines/files.

### 7. Structured Code Review Output Format
When asked to review code or a PR, report findings ordered by severity:
- `[CRITICAL]` Security vulnerability, data loss/corruption risk, broken auth/tenant isolation, or crash in production.
- `[HIGH]` Broken business requirement, race condition, N+1 query on large table, or missing transaction rollback.
- `[MEDIUM]` Missing edge-case handling, missing validation, architectural boundary violation, or convention drift.
- `[LOW / NIT]` Naming clarity, dead code removal, or minor readability improvement.
*(Every finding must include exact `file:line`, impact explanation, and concrete replacement code).*

**Mutation smoke (`L1`, stdlib only):** `python "shadow-quality/scripts/mutation_smoke.py" --repo . --skill <skill>` flips one comparison, `and`/`or`, `not` or boolean at a time in `<skill>/scripts/*.py`, reruns that skill's tests and restores the file. A skill whose mutants all survive has tests that cannot catch regressions. Run it on a clean working copy, because it edits scripts in place.

## 2. Execution Approval & Intent Boundary (`L0`–`L2`)
- Lint, strict typecheck, and `shadow_gate.py` are `L0`/`L1` on verified local workspaces, whereas **code review requests are strictly `L0_READ_ONLY`** (`0` source file mutations during review). Unrequested cross-module edits/cleanup require `L2` Monarch approval (`shadow-monarch/scripts/execution_approval_gate.py`).
- **Official-First & Code Review Checks (`OFFICIAL-FIRST-DEPENDENCY-POLICY.md`):** Flag PRs/changes that hand-write framework boilerplate instead of official generators, add unverified registry packages or floating `latest` pins in prod, replace local/SSO SDKs (`file:../sdk/...`) without approval, or invent unsupported SDK methods.

## Reference Guide

| Task / Scenario | Load Reference |
| :--- | :--- |
| Strict `tsconfig`, ESLint Boundary Fitness Rules, `shadow_gate.py`, Dead-Code Triage & Drift Audits | [references/fitness-functions-and-drift-gates.md](references/fitness-functions-and-drift-gates.md) |
| Skill Evaluation Harness (`validate_skill_evaluations.py`), Baseline Regression & Non-Compensatory Safety Gates | [references/skill-evaluation-and-regression-gates.md](references/skill-evaluation-and-regression-gates.md) |

Graded specialist scenarios live in [evaluations.md](evaluations.md) (6 scenarios).

## Decision checks

- MUST declare the comparison base, head revision, and actual scanned file set for a quality scan.
- MUST NOT promote an empty scan or a single static scanner result to VERIFIED-LOCAL readiness.
- MUST aggregate readiness only from required checks with executed, revision-bound evidence.
- MAY allow documented @ts-expect-error assertions in dedicated negative type tests when the compiler verifies them.
- MUST reject unexplained production suppressions and stale unused directives.

For CI use --base BASE --head HEAD on the clean checked-out head. Local
working-tree and --files paths are relative to --repo. A static scan alone
cannot establish readiness. Match the required lint, typecheck and test
receipts against the same revision and file hashes. Missing checks stay NOT_RUN.

The sole compiler exception is a documented // @ts-expect-error: reason
in tests/ or type-tests/ with a negative.test.ts filename or .negative.test.ts
suffix. Supply --compiler-receipt from a trusted CI producer. Its JSON must
include compiler "tsc", executed true, integer exit_code 0, full head SHA and
files mapping checked repository paths to SHA-256 hex digests. Include only
inputs actually compiled. Never trust receipts supplied by the patch author.
