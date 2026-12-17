# Changelog

## Unreleased

- `skill_router.py` `CROSS_SKILL_TOPICS` gains domain vocabulary for nine more skills (`shadow-init`, `shadow-accessibility`, `shadow-data`, `shadow-maintain`, `shadow-plan`, `shadow-privacy`, `antislop-human`, `antislop-copywriting`, `shadow-ai-eng`). The table only adds a companion, never replaces one. On the 441 evaluation scenarios the skill loaded rises from 317 to 355 (72% to 80%), loaded or listed rises from 415 to 421 (94% to 95%), 38 scenarios gain their skill, none lose it, no companion is removed, and 14 of 61 skills reach 100%. Patterns were tightened so `context window` does not trigger on `handoff`, `\d+-year-old` requires child/student nouns, and `sprint N` requires a planning phrase. Tests in `test_router_recall_batch3.py`.
- `skill_router.py --route` adds `candidate_skills`: the skills it ranked (owner candidates and the top retrieval hits) but did not load, each with the one-line description from its `SKILL.md`, so the agent can load one by meaning instead of seeing a bare name. About 1.4 KB per non-trivial route, empty for trivial prompts, never repeating a loaded skill. No existing field changes. `shadow-monarch/SKILL.md`, `GLOBAL.md` and evaluation MON-EVAL-09 describe the use.
- `skill_router.py` `CROSS_SKILL_TOPICS` now also carries domain vocabulary for `shadow-design`, `shadow-refactor`, `shadow-idds`, `antislop`, `shadow-marketing`, `shadow-pentest`, `shadow-architect`, `shadow-compat` and `shadow-resilience`. The table only adds a companion, never replaces one. On the 439 evaluation scenarios the skill loaded rises from 286 to 315 (65% to 72%), none lose their skill, no companion is removed, and 9 of 61 skills are at 100%. `shadow-pentest` needs a test verb (`tes DDoS`, `serang`), because the bare word "DDoS" in a reliability prompt wrongly added it. Tests in `test_router_domain_vocabulary.py`.
- `skill_router.py` routing rules for `shadow-sec` and `shadow-quality` now know the technical words their scenarios use (`Access-Control-Allow-Origin`, `script-src`, hard-coded keys, `ECB`, a committed `.env`, `CVE`, `sqlmap`, `confused deputy`, SQL built by string concatenation, and for quality `strict typing`, type casts, `try/finally` cleanup, PR review, no live LLM eval). Forwarded identity words (`X-Tenant-Id`, `caller permissions`, `multi-hop`) also bring `shadow-auth`. On the 439 evaluation scenarios the skill loaded rises from 271 to 286 (62% to 65%), `shadow-sec` goes from 1/10 to 10/10 and `shadow-quality` from 0/6 to 6/6, no scenario loses its skill, and 8 of 61 skills are at 100%. 8 new tests, 8 mutations caught.
- `evals/measure_skill_recall.py` routes every scenario of every skill's `evaluations.md` and reports how often the skill is loaded (271 of 439, 62%, on `main`; 6 of 61 skills at 100%). Baseline and per-skill table in `docs/measurements/2026-12-17-skill-recall.md`. No router behaviour changes.
- `skill_router.py` adds `CROSS_SKILL_TOPICS`: access-control words (`access control`, `IDOR`, `RBAC`, `ABAC`, `ReBAC`, `privilege escalation`, `tenant isolation`, `kontrol akses`, `hak akses`, `otorisasi`) add `shadow-auth`, and cache words (`cache`, `caching`, `CDN`, `stale-while-revalidate`) add `shadow-cache`, as task companions, even when another skill is the owner. Found by comparing needed and chosen playbooks: a "cache" prompt got no `shadow-cache`, and the `shadow-cache` evaluation prompts did not select it. On 360 prompts (activation cases, `evals.json` and every skill's evaluation scenarios) 354 route exactly as before and 6 only gain a companion. Probes: 11 recall and 14 precision strings, 7 mutations caught.
- `skill_router.py --route` adds `playbook_index`: every other playbook of the selected skills (the Reference Guide links plus every top-level `references/*.md`, so a file missing from the table is still listed) with a short "when to load" text, never repeating `recommended_playbooks`. The keyword match is not changed; the index makes a playbook it missed visible so the agent can load it by meaning. Playbooks are still read whole (a sections-only reading lost required rules in an A/B test). Routing output is otherwise identical to before on 21 prompts. `shadow-monarch/SKILL.md`, `GLOBAL.md` and evaluation MON-EVAL-08 describe the use.
- `shadow-monarch` `TOKEN-EFFICIENCY.md` §7 says when to use an MCP tool, a script, or a tool's file output, and to report cut results; new evaluation scenario MON-EVAL-07.
- `shadow-db-mcp` `inspect_database_schema` returns a summary (table names and column counts) above 50 tables unless `detail: 'full'` or `tables: [...]` is passed; `tables` returns those tables with their foreign keys and lists `missingTables`. Shaping arguments are checked before the database is contacted. `run_readonly_query` cuts text and JSON cells to `maxCellChars` (1000) with a `…[+N chars]` marker, shows binary cells as their size, and keeps only `columns` when given. 300 tables went from about 284 KB to 10 KB of output.
- `shadow-api-mcp` `discover_api_artifacts`, `compare_openapi_drift` and `validate_openapi_spec` cut every list to `maxItems` (100) and report `truncated` and `listTotals`; status fields such as `valid` are computed on the full lists.
- All three MCP servers return compact JSON tool results instead of two-space indented JSON, about 40 to 50% fewer bytes on large results.
- `shadow-api-mcp` `test_api_endpoint` masks sensitive response headers (`set-cookie`, `authorization`, API keys), query values, and fields in JSON, NDJSON and form-encoded bodies (tokens, passwords, secrets, credentials, key material) by default. `bodyRedacted: false` marks other text bodies, which are not masked. The returned body is cut to `maxBodyBytes` (16 KiB) with `bodyBytes` and `bodyTruncated`. `outputPath` saves the whole body to a new data file inside `projectRoot` (no dot-folders such as `.git` or `.github`, data extensions only); non-JSON bodies are saved byte for byte. Recorded OpenAPI examples mask request bodies, query values and responses while keeping each field's JSON type, so inferred schemas stay correct. File-write and recording errors are reported next to the HTTP result instead of replacing it. The old output needs `maxBodyBytes: 0` and `redact: false`. Measured with `evals/mcp_output_size.mjs`: a 2 MiB response went from about 3.3 MB to 19 KB of tool output.
- `shadow-git` adds reference 05 for moving to a new Git remote: per-host SSH key check, shallow and unrelated-history checks, `git cherry` for cherry-picked commits and a tree check for squash merges, stash `--index` and untracked-file collisions, upstream repointing by branch role, tags and LFS, and an audit before removing the old remote. Behaviours were checked on Git 2.45, and three common claims are corrected there. New evaluations GIT-EVAL-08 to 10.
- `shadow-init` structure rules are object-oriented by default (service classes with constructor-injected interfaces; structs and traits in Go and Rust; function components in React UI) and limit lines to 80 columns, with one argument or property per line when a call, literal or signature does not fit or has more than three items. All ten examples were rewritten in that shape and are checked for width, declared interfaces, compilation and formatter output.
- `shadow-init` adds a Code Readability & Structure section: vertical spacing, thin entry points, nesting of 2 to 3 levels, named boolean predicates, one awaited value per line, explicit braces, and lint rules per language, with one compiled example per detected language (TypeScript, JavaScript, Python, Go, Rust, PHP, Java, Kotlin, C#, Dart). In an existing `AGENTS.md` the section is inserted after Development Rules.
- `shadow-init` writes concrete project rules into `AGENTS.md` (overview, tech stack, per-stack development and security rules, commands, documentation map) above the optional Shadow block, makes `CLAUDE.md` import `AGENTS.md`, and creates missing `docs/` starters (PRD, SRS, architecture, ERD, API, security, testing, deployment). Existing sections and documents are never changed; missing rules are suggested for the agent to merge.
- `shadow-ai-eng` is now layered into six layers with 21 references: data and classical ML, deep learning, model adaptation, AI engineering, advanced RAG (agentic, parsing, GraphRAG), and serving and MLOps.
- New skill `shadow-prompt`: a question menu whose answers map to a fixed skill load list.
- New skill `shadow-idds`: government web UI on the INA Digital Design System, with a report-only checker.
- Mandatory Route Protocol in `GLOBAL.md`: route, ask with a question when the next step is open, load, print a receipt.
- Optional Claude Code route guard hook that checks the receipt against the files really opened.
- Activation eval: `claude-trace` agent measured from real tool calls, and one new Indonesian design case.
- Benchmark results in the README and a manual cross-agent route protocol sheet.

## 1.0.0 — 2026-12-08

First release of this repository: 63 skills for Claude Code, Codex, Gemini and compatible agents.

### Skills and routing
- New: `shadow-frontend`, `shadow-marketing`, `shadow-pentest`, `shadow-init`.
- Delivery chains (design to browser, API, deploy), reviewers for money, stock and uploads.
- No numeric limit on the skills, references or playbooks an agent loads for a task.
- Casual Indonesian: slang, abbreviations and everyday work requests are understood better.
- Component contract: no raw native controls in product UI, with a checker.

### Safety
- Installers only add or back up and update; no script deletes a tree; a guard rejects recursive deletes.
- Third-party code is staged on a private remote quarantine host, capped at 80% CPU, and retired after use.
- Borrowed packs are pinned by commit and SHA-256, audited, and never auto-updated.

### Borrowed upstream material
Brought to the latest upstream on 2026-12-08, including anti-slop 4.1.0 with `antislop-pixel`.
See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [the security audit](docs/UPSTREAM-SECURITY-AUDIT.md).

### Known limits
- Router accuracy on everyday Indonesian is partial: 27 of 40 on a held-out casual set written by the maintainer.
- `shadow-frontend`, `shadow-marketing`, `shadow-pentest` and `shadow-init` have no held-out routing cases.
- Agent behavior (whether guides are opened and followed) has not been measured; see `evals/MANUAL-AGENT-EVAL.md`.
- Whether Codex or Gemini load nested `SKILL.md` files inside borrowed packs is unconfirmed; Claude Code does not.
- The guard hook is shipped but not enabled automatically.
