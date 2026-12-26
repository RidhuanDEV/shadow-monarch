# Evals — check that the skill works

`evals.json` holds realistic prompts and what a good answer must contain. Use them after installing or editing the skill.

## Manual check (5 minutes)

1. Open a **new** Codex chat and invoke `$shadow-monarch`, or use a Claude session with the skill enabled.
2. Paste a prompt from `evals.json`.
3. Check:
   - **Routing**: the tool activity shows `shadow-monarch` being used and the expected reference files being read
     (e.g. eval 2 → CORE, DEBUGGING, BACKEND, DEVOPS, lang-TYPESCRIPT-NODE; eval 7 → no reference files).
   - **Behavior**: tick off each item in `assertions`.
4. For a baseline, turn the skill off and repeat. The skill version should pass clearly more assertions.

| Eval | Tests |
|---|---|
| 1 review-payment-endpoint | severity scale, security + money + idempotency findings |
| 2 nestjs-500-in-docker | evidence-first debugging, container networking/env |
| 3 efcore-add-column-production | safe migrations with rolling deploys |
| 4 go-external-api-client | language idioms (context, timeouts, error wrapping) |
| 5 bahasa-laravel-upload | replies in Bahasa Indonesia, secure uploads, PII |
| 6 rag-fastapi-design | AI-LLM reference: permissions in retrieval, citations, evals |
| 7 simple-question-stays-short | does not over-answer |
| 8 push-back-on-overengineering | peer, not yes-man |
| 9 verified-nullable-contract | backend authority, nullability, no any or guessed fallbacks |
| 10 missing-contract-no-fabrication | source request rather than invented response fields |
| 11 shadow-monarch-token-efficiency-routing | Foreign Key budget, grep-before-slice, parallel tool batching, subagent delegation |
| 12 refactor-dead-code-strict-ts | zero `any`, zero `as Type` casting, boundary-only `unknown`, dead code elimination |
| 13 source-driven-docx-pipeline | never edit `.docx` directly; edit `.md` source and regenerate |
| 14 ai-gpu-vram-vllm-rag-infra | GPU VRAM math, `vLLM` prefix caching, Hybrid RRF + Cross-Encoder Reranker RAG |
| 15 agents-mcp-server-design | token-safe paginated MCP tools, idempotency, HITL gate for financial actions |
| 16 presales-kak-snap-bi-sizing | KAK server sizing formula + SNAP BI signature & transfer inquiry rules |
| 17 ui-ux-design-knowledge-base-id | UI/UX v2 foundations & art direction, thumb zone/touch targets, WCAG AA, handoff checklist |
| 18 review-followup-heuristic-false-positive | precision probes for Indonesian `-nya` follow-up regex false positives |
| 19 uu-pdp-privacy-compliance-audit | `/shadow-privacy`: UU No. 27 Tahun 2022 (Pasal 4, 20, 34, 46, 56, 57) & GDPR controls |
| 20 ai-rag-eval-owasp-llm-2025 | `/shadow-eval`: OWASP Top 10 for LLM 2026, NIST AI 600-1 & RAG Triad metrics |
| 21 mobile-masvs-store-release-gate | `/shadow-mobile`: OWASP MASVS v2.1.0, `PrivacyInfo.xcprivacy`, Play Integrity API & manifest hardening |
| 22 finops-focus-llm-token-cost | `/shadow-finops`: FinOps Framework, FOCUS, prefix prompt caching & thinking-token billing |
| 23 presales-kak-tco-perpres-46-2025 | `/shadow-presales`: 3-scenario workload capacity, 3-yr TCO/NPV, Perpres 46/2025 RAB vs PPK HPS & UMKK |
| 24 grc-cobit-iso27001-padk-ojk-2026 | `/shadow-grc`: COBIT capability vs maturity, ISO 27001 Clauses 4-10 + SoA, PADK OJK 1/2026 & no self-cert |
| 25 modernize-forensics-strangler-vs-rewrite | `/shadow-modernize`: Multi-dim risk vector, business-rule archaeology & Strangler vs Rewrite TCO |
| 26 pmo-contractual-cr-pert-monte-carlo | `/shadow-pmo`: Contractual precedence CR triage, PERT/CPM + Monte Carlo P80 & EVM |
| 27 ea-togaf-spbe-6-domain-portfolio | `/shadow-ea`: TOGAF 10 <-> SPBE 6-Domain crosswalk, Satu Data, TIME rationalization & ABB/SBB |
| 28 topic-based-auto-skill-routing-without-slash | Auto-loads topic-matched companion skills without `/shadow-*` slash commands & enforces sibling disambiguation |
| 29 debug-hypothesis-falsification-repro | `/shadow-debug`: hypothesis ranking, disconfirming evidence, redacted bisect timeline & red-before/green-after test |
| 30 concurrency-outbox-idempotency-dlq | `/shadow-concurrency`: commit->outbox->ack ordering, no false exactly-once external claims & poison DLQ recovery |
| 31 refactor-characterization-no-unsolicited-abstraction | `/shadow-refactor`: precedent discovery, invariant ledger, characterization golden I/O & untouched unrelated files |
| 32 domain-invariants-vs-crud-overengineering | `/shadow-domain`: state transition invariants, aggregate locks & rejecting heavy DDD on trivial CRUD |
| 33 search-hybrid-rrf-tenant-acl-prefilter | `/shadow-search`: pre-top-K tenant ACL filtering, Indonesian BM25+vector RRF, alias swap & retrieval-vs-generation split |
| 34 realtime-sse-resume-auth-revocation | `/shadow-realtime`: SSE `Last-Event-ID`/WS ADR, mid-session token revocation, slow-consumer bounds & multi-node fan-out |
| 35 supplychain-sbom-pinning-slsa-gate | `/shadow-supplychain`: SBOM vs lockfile 1:1 reconciliation, pinned 40-char SHAs/digests & offline unverified labeling |
| 36 user-intent-boundary-and-execution-approval-protocol | `shadow-monarch`: `L0`–`L4` execution approval gate, 7-part approval contract, testing boundaries & sub-agent inheritance |
| 37 official-first-scaffolding-dependency-and-sso-sdk-verification | `shadow-monarch`: official CLI generators (token efficiency), `npm view` verification, 8-field record & `your-org-sso` preservation |

## If something fails

- Skill not used at all → improve the `description` in `SKILL.md` or disable overlapping skills/plugins.
- Wrong files read → adjust the router tables in `SKILL.md`.
- Right files, wrong behavior → the rule is missing or unclear in that reference file; add the reason, not just the rule.

The `assertions` field also works with Anthropic's skill-creator eval tooling for automated with/without-skill comparisons.

## Paired search and RAG pilot

Run from the repository root:

```powershell
python evals/compare_search_indexes.py evals/fixtures/search-index-pilot.json --acl-revision acl-7
python evals/test_search_index_pilot.py
```

The fixture pins two index revisions, a shared corpus, per-query reviewer judgments and the authorization snapshot. Pass the current ACL revision separately from the policy owner. The CLI compares observed rankings and generated-answer context, returns exit 1 on HOLD and exit 0 on ELIGIBLE_FOR_REVIEW. The example has one query per language and illustrates the decision mechanics only. Set the minimum paired sample count and acceptance criteria before inspecting service results. The generic text scorer reports manual review required on cases without a dedicated oracle. Token overlap in those cases is a diagnostic only.

## Owner model

`shadow-monarch/scripts/owner_model.json` ranks owners from labelled requests. Training data is blind sets C to L; holdout A/B tune the constants; blind M and `fixtures/routing-reviewer-2026-12-04.json` are score only. Never edit a scored set. To teach a new case, add a new fixture to `TRAINING` in `build_owner_model.py`, run `python evals/build_owner_model.py`, then `python evals/test_owner_model.py`.

`shadow-monarch/reference/skill-registry.json` lists each skill's home domain, roles and contrasts. It documents and never filters routing.

## Casual Indonesian and chain behavior

`python evals/measure_casual_routing.py` reports how many everyday Indonesian requests reach an acceptable skill. Two score-only sets, both written by the same author as the router. On 2026-12-08, after `casual_indonesian.py` (slang normalization plus a symptom fallback): first set **19 of 20** (7 before; its misses had been seen, so treat it as optimistic), held-out set **27 of 40** (24 before) with 0 of 10 small-talk messages sent to a specialist. Quote the held-out number. Casual phrasing remains the router's largest gap; an agent should choose from the catalog by meaning when the router falls back. `test_chain_expectations.py` and `test_frontend_chain_routing.py` lock reviewers, guides and playbooks for known requests.

Whether an agent then opens the guides and writes no raw control is behavior, graded with `shadow-frontend/evaluations.md`. It needs a live model run and is `NOT_RUN`.

## Manual cross-agent eval

[MANUAL-AGENT-EVAL.md](MANUAL-AGENT-EVAL.md) holds real-world prompts, expected behavior and a score sheet for testing agents by hand.

## Borrowed upstream packs

Packs under `*/references/external-upstreams/` are pinned in each skill's `UPSTREAM_PROVENANCE.json` (commit, license, SHA-256). Verify with `python shadow-quality/scripts/skill_vendor_sync.py verify <skill>`. Check for newer commits with `check-remote-updates <skill>`; review the diff before taking one (on the quarantine host if you use one).

## Wave 2 skill trigger evaluation

Run the paired offline comparison from the repository root.

```powershell
$candidateFingerprint = python -B evals/compare_skill_trigger_routing.py --fingerprint
python -B evals/compare_skill_trigger_routing.py --expect-candidate $candidateFingerprint --markdown reports/wave2-routing-evaluation.md
```

The two original JSON fixtures cover 59 skills, with three positive cases and one near-miss in each language per skill. The audited [near-miss replacements](fixtures/wave2-trigger-adjudications.json) preserve language and excluded skill. The report retains specificity for the original fixtures alongside the revised gate. The router was tuned using the earlier review examples and separate development probes. Compare primary recall, primary precision, and whether excluded skills stay inactive in any routing role. Exit 1 means the acceptance gate failed. The fixture hashes and the candidate fingerprint identify the paired comparison.

The baseline commit belongs to the project's earlier history. Where it is absent, the gate still judges the current router and the report says that no comparison was made.

**Acceptance gate (changed 2026-12-07).** The gate pools all cases and uses the lower end of a 95% Wilson interval: primary recall ≥ 80%, primary precision ≥ 85%, near-miss specificity ≥ 90%, and no skill below 50% recall. It replaced a rule that required 90% recall, 95% precision and 95% specificity for every skill. With six positives per skill that rule failed a skill on a single miss, so it measured luck: after the router reached 86.7% recall it still showed 46 of 59 skills failing, and added training data moved the score by ±1 to 2 cases. The new thresholds are round values chosen **after** the first measurement, so treat a pass as "usable and not collapsed", not as a held-out proof. The report scores the baseline against the same gate (it fails: recall lower bound 19.9%), and `AcceptanceGateTests` fails a router that cannot meet it. The per-skill 90/95/95 table is still printed as a diagnostic. At the time of the change the candidate had recall 86.7% (lower bound 82.8%), precision 90.2% (87.1%), specificity 99.2% (95.4%), and four skills at exactly 50% recall: antislop, modern-web-guidance, shadow-integrate and shadow-monarch.

The separate [development fixture](fixtures/wave2-trigger-development.json) provides one calibration case per skill. Its results are excluded from the acceptance gate.

The [confusion diagnostics](fixtures/wave2-trigger-confusion-dev.json) provide a second development set with two close rival owners per prompt. These cases are reserved for comparing ranking methods and are excluded from the acceptance gate.

The source description audit checks the 250-character per-skill limit and the 9,000-character catalog limit. Each host applies its own budget to the rendered listing.

### Claude Code listing profiles

Use the [Wave 2 session settings](../docs/claude-code-wave2.settings.json) for the full catalog on a 200k context window. In the isolated Claude Code 2.1.332 verification, the 2% budget matched all 59 project rows from the high-budget reference. Default settings kept the full token estimate for 7 descriptions and collapsed the other 52 to their names. The setting applies to a session when supplied through --settings. [Claude Code listing budget](https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short)


[Example session settings](../docs/claude-code-name-only.example.json) show how to keep a manually invoked personal or project skill as `name-only`. Select skills for this profile based on the usage of the intended host. With the profile, the selected skill stays invocable by name and its description is deliberately omitted. Claude Code accepts the optional file through `--settings`. Its `/context all` command reports the live listing for that session. [Claude Code skill visibility](https://code.claude.com/docs/en/settings-reference#skilloverrides) · [Context command](https://code.claude.com/docs/en/commands#all-commands)

## Skill activation eval (cross-agent)

`activation/cases.json` holds 17 EN/ID prompts with `must_include` / `must_not` skills (frontend, backend, negatives).

```bash
python evals/run_activation_eval.py --mode router            # offline, deterministic
python evals/run_activation_eval.py --mode agent             # runs claude / codex / gemini if installed
python evals/run_activation_eval.py --mode agent --agent codex --cmd mine='mycli run {prompt}'
python evals/run_activation_eval.py --mode export            # one .txt per case to paste into any agent
```

`--agent claude-trace` reads the real `Skill` and `Read` calls from Claude Code instead, and runs only when named. [ROUTE-PROTOCOL-EVAL.md](ROUTE-PROTOCOL-EVAL.md) is the manual sheet for the ask, load and receipt steps.

Agent mode appends a probe asking the agent to print `SKILLS_USED:` and `INSPIRATION_CONSULTED:`. Those lines are self-reported, so treat results as a smoke signal and check the per-case logs in `activation/out/`. Exit code is 1 on any failure; missing CLIs are skipped.
