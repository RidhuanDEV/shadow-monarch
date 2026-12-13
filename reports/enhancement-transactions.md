# Transaction and decision helper verification

Base `main` at `5d2bffd9a71e7591c63d45ae6694124ed98fba80`. Status **IMPLEMENTED**. The review targeted `1ecb336`. Findings at the start of this work are mapped in [enhancement-baseline-20261212.md](enhancement-baseline-20261212.md). The measurements below cover the combined handoff and resumed working tree. All inputs were local fixtures.

## Results by owner

| Owner | Python tests passed | Changes and exercised cases | Not measured |
| --- | ---: | --- | --- |
| shadow-api | 11 | OpenAPI 3.0/3.1 subset with inline and local component schemas, request and response compatibility direction, header inheritance, member versus project profiles. Two SQLite in-memory connections tested contention and replay, six precommit rollback points, access revocation and simulated lost ACK. | Full OpenAPI validation, external refs, PostgreSQL lock and disconnect behavior, HTTP server, real process crash |
| shadow-domain | 11 | Graph reachability, terminal declarations and edge evidence. TypeScript arithmetic rejected overflow, fractional quantity and currency mismatch. | Actual business approvals, database CAS, tax and FX rounding rules |
| shadow-db | 6 | Lock budget, runner transaction, concurrent index, NOT VALID checks and function-local search path and privileges. | Full PostgreSQL parser, inherited permissions, actual RLS policy isolation, connection pool reuse, failed index recovery |
| shadow-auth | 30 | Policy matrix plus TypeScript return path and same-site CSRF controls. The reference defines single-successor refresh rotation and monotonic family revocation. | Browser cookie handling and refresh/logout races on a real store |
| shadow-concurrency | 18 | Worker generation, stale ACK and failure, incomplete evidence, replay and retry limits. The delay function preserves a server minimum above the backoff cap. | Broker crash, actual outbox relay, consumer delta gaps and multi-tenant effect delivery |
| shadow-integrate | 17 | Signed payload parsing, sidecar mismatch, identity, digest collision, refund rules and timeout reconciliation. One half-open probe and stale-result protection tested in Node. | Real provider signatures, timed-out remote writes, partial refunds, fleet-wide breaker permits |
| shadow-plan | 4 | Dependency shape, blocked descendants versus cycles, all ACs and checklist items, approval tiers, reference resolution, pending gates. | Authenticity and hierarchy of an approved baseline and live approvals |
| shadow-modernize | 18 | Missing evidence per weighted dimension, confidence domain, normalized weight total, explicit cost factors and cost gap to second place. | Real cost calibration, joint factor distributions and legacy characterization |
| shadow-presales | 33 | CPU failover after single or multiple node loss, defaults, price basis, separate domestic and supplier indicators, internal CAPEX share. | Actual failover, quote and tax verification, legal procurement assessment |
| shadow-pmo | 18 | Conflict-first contract review, absent clauses, conditional schedule estimates and one-iteration precision warning. | Clause authenticity, resource and calendar constraints, correlated risks and quantile convergence |
| shadow-ea | 14 | Missing capability, duplicate ID, multiple mappings, independent TIME scores, candidate overlap and structural domain screening. | Consumer archaeology, semantic coverage and approval of retirement |
| shadow-grc | 21 | Missing focus objective, duplicate evidence, unique control IDs, taxonomy, full and partial SoA structure. | Independent assurance, evidence authenticity and operating effectiveness |
| shadow-finops | 17 | Finite usage and rates, prefix-only discounts, cache writes with negative savings, reasoning double counting. USD parameter scenario and normalized billing buckets with dated metadata and per-TTL write rates. | Actual invoices, non-USD conversion, storage and provider-specific tariffs |
| shadow-handover | 10 | Receipt checks plus TypeScript probes of missing inventory, duplicate assets, stale consumer versions, manual applicability and exception review. | Production cutover, signed clauses, exception authority and contractual acceptance |

## Executed checks

- Each owner above ran `python shadow-monarch/scripts/bounded_exec.py --timeout 45 --idle-timeout 20 -- python -B -m unittest discover -s <owner>/tests -v`. All 228 tests passed across 14 suites.
- Extracted each TypeScript code block from the named reference and fed it with positive and negative assertions to `node --input-type=module-typescript` over stdin, with an eight-second timeout per process. All ten probes passed on Node v26.14.0. They exercised `returnPath`, `isCsrfOriginAllowed`, `addOrderLine`, `computeFullJitterBackoffMs`, `CircuitBreaker`, `evaluateBastItemStatus`, `auditVaultCutoverManifest`, `evaluateContractualCrTriage`, `computeScenarioVcpu` and `classifyTimePortfolio`. Runtime assertions do not establish static typing.
- `git -c core.safecrlf=false diff --check -- <14 owner directories>` passed. The first static gate identified dynamic table interpolation in the SQLite test fixture. Replaced it with one static query and reran all suites and the gate.
- `python -B shadow-quality/scripts/shadow_gate.py --repo . --probes-verified --files <82 tracked owner changes plus the two new SQLite files>` through the same watchdog returned SCAN_PASS, 0 violations and 0 warnings. The gate capped readiness at IMPLEMENTED. No Docker, live provider, third-party installation or production runs. The FinOps reference now cites [OWASP LLM10:2025 Unbounded Consumption](https://genai.owasp.org/llmrisk/llm102025-unbounded-consumption/).

## Consumer changes

- Use real OpenAPI operations in place of summary fields. Unsupported shapes yield INCOMPLETE. Pass `--project-problem-profile` to enforce stricter problem members. Incomplete observations leave transport evidence unmeasured.
- Webhook fixtures need signed identity fields and duplicate event digests. Traces need generation tokens. PostgreSQL SECURITY DEFINER lint expects an explicit transaction with matching revoke and grant.
- Plan consumers can use `waves` for graph order and `executable_waves` only after evidence checks. Supply reviewed clause IDs for change triage.
- The presales helper replaces the misleading `perpres_46_2025_checks` key with `internal_capex_target`. `statutory_assessment` stays NOT_MEASURED. Updated in-repository callers. External consumers were not measured.
