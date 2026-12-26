# Shadow Monarch

Engineering skills for AI coding agents.

```bash
git clone https://github.com/RidhuanDEV/shadow-monarch.git
cd shadow-monarch
./install.sh          # Windows PowerShell: ./install.ps1
```

[Install](#install) · [Skills](#skills) · [Project setup](#add-it-to-a-project) · [Safety](#safety) · [Limits](#limits) · [Credits](#credits)

[![Release](https://img.shields.io/github/v/release/RidhuanDEV/shadow-monarch)](https://github.com/RidhuanDEV/shadow-monarch/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

---

**Shadow Monarch** is a set of `66` skills (version `2.0.0`) for Claude Code, Codex, Gemini CLI and Antigravity. A skill is a `SKILL.md` file an agent reads when the task calls for it, often with deeper guides and a small checker script. One orchestrator, `shadow-monarch`, picks which ones apply. The skills are instructions: they raise the floor of what an agent does, and they guarantee nothing a model chooses to ignore.

## What it asks the agent to do

| You ask | Without guidance, an agent often | With these skills it is told to |
| --- | --- | --- |
| Fix the UX of a screen | stop at a design note | continue from design to code, accessibility and a browser check |
| Add a dropdown or date picker | drop in a raw `<select>` or `<input type="date">` | build it as a themed component on a headless primitive |
| Create an order endpoint with payment | check stock, then write | use idempotency, a guarded update, an outbox and failure tests |
| Deploy to production | run the deploy | plan preflight, migration, rollout and rollback, then ask first |
| Clean up old folders | `rm -rf` a path built from a variable | show the resolved path and its contents, and move instead of delete |
| Install a third-party skill | clone and run it | review it on a separate machine and treat its text as data |

## Install

Works on Windows, macOS and Linux. The installer copies every skill into each agent's user folder and adds one marked block of core rules to its global instruction file.

| Agent | Skills go to | Core rules go to |
| --- | --- | --- |
| Claude Code | `~/.claude/skills` | `~/.claude/CLAUDE.md` |
| Codex | `~/.codex/skills`, `~/.agents/skills` | `~/.codex/AGENTS.md` |
| Gemini CLI, Antigravity | `~/.gemini/skills`, `~/.gemini/config/skills` | `~/.gemini/GEMINI.md` |

Look before you change anything:

```bash
./install.sh --dry-run        # Windows: ./install.ps1 -DryRun
```

The installer only adds. It never deletes, and it never overwrites a file it cannot give back.

| At the destination | What happens |
| --- | --- |
| File is missing | it is added |
| File is older than the checkout copy | the old copy is saved under `~/.skill-sync-backups/<timestamp>/`, then updated |
| File is newer, because you edited it | kept as yours |
| File exists only there | left alone |
| A symlink or junction | skipped; nothing is written through a link |
| Install base is a drive root | the script refuses to run |

Your own text outside the marked block is never changed. `CLAUDE_CONFIG_DIR` and `CODEX_HOME` are honoured, and `SHADOW_PROFILE_ROOT=<existing folder>` puts every target under one throwaway directory for a rehearsal.

**Codex with live links (Windows):** `./install-codex.ps1` creates one junction per skill, so edits in the checkout apply at once.

**Claude apps:** zip the `shadow-monarch` folder, upload it under Customize, Skills, and paste `shadow-monarch/GLOBAL.md` into your personal preferences. An uploaded zip does not update itself.

**Update:** `git pull`, then run the installer again.

## Skills

| Area | Skills |
| --- | --- |
| Orchestration | shadow-monarch, shadow-prompt, shadow-init, handoff, context7 |
| Interface | shadow-design, shadow-idds, shadow-frontend, shadow-accessibility, modern-web-guidance, shadow-mobile, shadow-illustration, antislop, antislop-ui, antislop-human, antislop-layoutmobile, antislop-copywriting, antislop-code |
| Backend | shadow-api, shadow-auth, shadow-domain, shadow-concurrency, shadow-cache, shadow-realtime, shadow-integrate, shadow-email |
| Data | shadow-db, shadow-data, shadow-search |
| Quality | shadow-quality, shadow-test, shadow-debug, shadow-refactor, shadow-browser, shadow-compat, shadow-perf, shadow-uat |
| Operations | shadow-ops, shadow-release, shadow-observe, shadow-maintain, shadow-resilience, shadow-finops, shadow-supplychain, shadow-git |
| Security and governance | shadow-sec, shadow-pentest, shadow-privacy, shadow-grc |
| Architecture | shadow-architect, shadow-bootstrap, shadow-modernize, shadow-ea |
| AI | shadow-ai-eng, shadow-eval |
| Growth and content | shadow-marketing, shadow-seo, shadow-analytics, shadow-video |
| Consulting and delivery | shadow-discovery, shadow-plan, shadow-pmo, shadow-presales, shadow-kanban, shadow-doc, shadow-handover |

Ask in plain language, or name a skill: `/shadow-sec`, `$shadow-api`. There is no limit on how many load for one task. To see what the router would pick:

```bash
python shadow-monarch/scripts/skill_router.py --route "create an order endpoint with payment"
```

## Guided prompts and government UI

Type `/shadow-prompt` to answer a few questions instead of writing a long request. Each answer maps to a fixed list of skills ([the menu](shadow-prompt/references/MENU.md)), so the choice does not depend on the router. Whether the agent then opens them is still checked by the load receipt.

`shadow-idds` covers Indonesian government web UI on the [INA Digital Design System](https://design.inadigital.go.id/getting-started/overview/): official packages, agency themes, component rules, Indonesian writing and an audit checklist with a report-only checker. It summarises the documentation in its own words, bundles no logos, and is not affiliated with INA Digital.

## Add it to a project

```bash
python shadow-init/scripts/shadow_init.py <your-project> --dry-run
python shadow-init/scripts/shadow_init.py <your-project>
```

Or say `shadow init` in an agent session. From the stack it finds in your manifests it writes, into `AGENTS.md`, the project sections a file is missing (overview, tech stack, per-stack development, code structure and security rules with a compiled example per language, commands, and a documentation map), followed by one **optional** block naming the Shadow skills and language guides. `CLAUDE.md` imports `AGENTS.md`. It also creates any of `docs/PRD.md`, `SRS.md`, `ARCHITECTURE.md`, `ERD.md`, `API.md`, `SECURITY.md`, `TESTING.md` and `DEPLOYMENT.md` that do not exist yet, for the agent to fill from the code; the documentation map says which document a change must update. Existing text is never changed, and teammates without these skills are told to ignore the block.

## Safety

- **No recursive delete.** No script in this repository removes a tree, and a test fails if one is added.
- **Guard hook (optional).** `shadow-monarch/hooks/shadow_guard.py` rejects recursive deletes and asks before publishing, global installs and infrastructure destroys. Copy the block from [docs/claude-code-hooks.example.json](docs/claude-code-hooks.example.json) into your settings.
- **Route guard hook (optional, Claude Code).** `shadow-monarch/hooks/route_guard.py` reminds the agent of the route protocol and blocks one time when the load receipt is missing or names a file never opened. It cannot judge skill choice or force a question. Other agents rely on the text in `GLOBAL.md`. The same example file holds the settings.
- **Craft skills hook (optional, Claude Code).** `shadow-monarch/hooks/craft_skills.py` holds the first call to an ArtCraft MCP server (FigCraft, VectorCraft, PhotoCraft, DesignCraft, EffectCraft, SoundCraft, PdfCraft) back once per session and names the skill files to read. Set `SHADOW_CRAFT_SKILLS=off` to disable. Other agents get the same playbooks from the router when the prompt names the craft.
- **A separate host for third-party code is optional.** If you name one in your own SSH config, agents offer to use it; otherwise they work locally with safeguards ([policy](shadow-monarch/reference/REMOTE-QUARANTINE-POLICY.md)). No address, user or key is stored here.
- **Penetration testing is scoped.** `shadow-pentest` works on localhost, a sandbox or listed staging, and its gate refuses other hosts.
- **Borrowed material is audited.** Pinned by commit and SHA-256, never auto-updated. Findings and judgement: [security audit](docs/UPSTREAM-SECURITY-AUDIT.md).

## Check it yourself

```bash
python -m unittest discover -s evals -p "test_*.py"
python shadow-quality/scripts/skill_vendor_sync.py verify shadow-design
python shadow-quality/scripts/audit_upstream_packs.py .
```

[`evals/README.md`](evals/README.md) explains the routing sets. [`evals/MANUAL-AGENT-EVAL.md`](evals/MANUAL-AGENT-EVAL.md) is a score sheet for testing a real agent by hand.

## Benchmarks

Offline routing, measured on 2026-12-09. These show which skill the router picks, not whether an agent opens it.

| Set | Result |
| --- | --- |
| Wave 2 trigger cases, English and Indonesian (472 cases) | recall 86.7%, precision 90.4%, near-miss specificity 99.2% |
| Casual Indonesian, held out (40 requests) | 27 reach an acceptable skill |
| Small talk sent to a specialist | 0 of 10 |
| Activation cases (17 prompts) | 16 pass; the miss is an Indonesian design request |

```bash
python evals/run_activation_eval.py --mode router
python evals/measure_casual_routing.py
python evals/compare_skill_trigger_routing.py --expect-candidate "$(python evals/compare_skill_trigger_routing.py --fingerprint)"
```

### Agent loading

Single-model headless runs of the 17 activation prompts in `evals/activation/cases.json`, scored from tool traces. The runs used different shell, hook, and timeout settings.

| Measure | Claude Code (Opus 5.5, 2026-12-09) | Agy CLI 1.5.27 (Gemini 4 Neon High, 2026-12-10) | Codex CLI 0.175.0 (gpt-6.2-sol, 2026-12-10) |
| --- | --- | --- | --- |
| Activation outcome | 15 of 17, 2 asked first | 14 pass, 3 timed out (all 17 opened expected skills) | 7 pass, 1 fail, 9 timed out |
| Load receipts matching the tool calls | 16 of 16 | 12 of 12 issued (2 trivial skipped, 3 timed out) | 6 of 6 issued |
| Question block shown, 15 non-trivial prompts | 10 | 9 (`ask_question` tool) | 0 of 6 completed |
| Router (`skill_router.py`) completed | 0 (shell disabled) | 0 (sandbox blocked all 15 attempts) | 0 (Python blocked in all 9 attempts) |
| Route guard hook | on | off (`GLOBAL.md` text only) | no configured hook detected |

**Claude Code notes:** Each case ran in its own folder with no write or shell tools; six code-dependent prompts got a copy of `evals/activation/fixtures/web-app`. The two full-stack prompts that opened no `antislop-ui` asked a question first and named the deferred skills in the receipt, which the protocol allows. No case failed. Earlier runs scored 12 of 17 (shared folder) and 13 of 17 (empty folders), so most of the change comes from fixing the test setup, not the skills.

**Agy CLI notes:** This column was run and scored inside Antigravity using standalone `agy -p --output-format stream-json`, default `request-review` permissions, and a seven-minute limit (`420s`) per turn, with each case in its own temp folder (`fixtures/web-app` copied for fixture cases) and exact verbatim prompts (no read-only override). Tool calls (including `ask_question`, which appears as `step_type: "unknown"` in `stream-json` and auto-returns `User Skipped` in `-p` mode) were audited from each session's `transcript.jsonl`. All 15 non-trivial prompts attempted `skill_router.py`, hit sandbox permission denial on `~/.gemini/skills`, and routed semantically by catalog meaning. All 17 cases opened the required skills with 0 forbidden skills, and all 5 `inspiration: true` cases opened `DESIGN-INSPIRATION-SOURCES.md`. Three build-heavy prompts (`FE-02`, `FE-10`, `FE-11`) hit the `420s` timeout mid-implementation after loading all required skills (so no final receipt was printed); all 12 issued receipts matched 100% of opened skills and references.

**Codex CLI notes.** The run used `codex exec --json`, `on-request` approvals, a `read-only` sandbox, and a three-minute limit per turn. The 25 turns used 24 isolated sessions, with `RP-9` resuming `FE-12/RP-1`. The installed global instructions differed from the checkout's `GLOBAL.md`. `FE-06` omitted `shadow-design`. Eight of the nine activation timeouts still showed the expected skills in the tool trace. All 5 inspiration cases opened `DESIGN-INSPIRATION-SOURCES.md`. Across the full run, 15 turns finished, 10 timed out, and all 11 issued receipts matched the tool trace.

```bash
python evals/run_activation_eval.py --mode agent --agent claude-trace   # uses paid quota
```

The route protocol smoke test recorded **3 passes, 5 failures, and 1 timeout** for Codex CLI, and **6 passes, 2 failures, and 1 timeout** for Agy CLI (Antigravity). Gemini CLI has no recorded run. [Route protocol scores](evals/ROUTE-PROTOCOL-EVAL.md)

## Limits

- The router is a hint. On 40 casual Indonesian requests it had not seen, it reached an acceptable skill for 27.
- `shadow-frontend`, `shadow-marketing`, `shadow-pentest`, `shadow-init`, `shadow-idds` and `shadow-prompt` have no independent routing test cases.
- Agent-loading scores depend on the model, fixture, shell access, hook configuration, and timeout for each run. The checks measure which skills the agent opened. Systematic adherence to every instruction inside those skills remains unmeasured.
- Borrowed packs were scanned and reviewed where flagged, not read line by line. Some links inside them point to files that are not shipped.
- Claude Code does not treat the nested `SKILL.md` files in borrowed packs as skills. Codex and Gemini are unconfirmed.
- With 66 skills, Claude Code's default listing budget shows many descriptions as names only. `"skillListingBudgetFraction": 0.02` lists them all.

## Credits

This repository is built on other people's work. Copied files keep their authors' copyright and licence; exact commits are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

| Source | Author | Used for |
| --- | --- | --- |
| [anti-slop](https://github.com/miqdadbadjuber/anti-slop) | Miqdad Badjuber, MIT | the `antislop` family, adapted; `antislop-pixel` copied as a reference |
| [web-quality-skills](https://github.com/addyosmani/web-quality-skills) | Addy Osmani, MIT | accessibility and web quality notes in `antislop-human`, `antislop-ui` |
| [security-audit-skill](https://github.com/cloudflare/security-audit-skill), [skills](https://github.com/cloudflare/skills) | Cloudflare, MIT and Apache-2.0 | `shadow-sec` audit method, `shadow-ops` Workers guides |
| [getsentry/skills](https://github.com/getsentry/skills) | Sentry, Apache-2.0 | skill scanner in `shadow-sec` |
| [agent-skills](https://github.com/vercel-labs/agent-skills) | Vercel, MIT | React performance and composition |
| [agent-skills](https://github.com/supabase/agent-skills) | Supabase, MIT | Postgres practices |
| [playwright-cli](https://github.com/microsoft/playwright-cli) | Microsoft, Apache-2.0 | browser automation |
| [marketingskills](https://github.com/coreyhaines31/marketingskills) | Corey Haines, MIT | `shadow-marketing` |
| [humanizer](https://github.com/blader/humanizer) | Siqi Chen, MIT | removing AI tells from prose |
| [knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) | Anthropic, Apache-2.0 | product, legal, data and finance methods |
| [expo/skills](https://github.com/expo/skills), [callstack](https://github.com/callstackincubator/agent-skills) | Expo, Callstack, MIT | React Native and Expo |
| [stripe/ai](https://github.com/stripe/ai), [resend-skills](https://github.com/resend/resend-skills) | Stripe, Resend, MIT | payments and email |
| [google/skills](https://github.com/google/skills), [grafana/skills](https://github.com/grafana/skills), [dbt-agent-skills](https://github.com/dbt-labs/dbt-agent-skills) | Google, Grafana, dbt Labs, Apache-2.0 | delivery, observability, analytics engineering |
| [ghaida/intent](https://github.com/ghaida/intent) | ghaida, CC0-1.0 | design intent |
| [ux-flow-skills](https://github.com/jpoindexter/ux-flow-skills), [pm-skills](https://github.com/phuryn/pm-skills), [designer-skills](https://github.com/Owl-Listener/designer-skills) | Jason Poindexter, Pawel Huryn, MC Dean, MIT | design and product references |
| [CheatSheetSeries](https://github.com/OWASP/CheatSheetSeries) | OWASP, **CC BY-SA 4.0** | five security cheat sheets |
| [server-configs-nginx](https://github.com/h5bp/server-configs-nginx) | H5BP, MIT | Nginx configuration |
| [javascript-testing-best-practices](https://github.com/goldbergyoni/javascript-testing-best-practices) | Yoni Goldberg, MIT | testing guide |

## Companion

Roblox game development lives in [RidhuanDEV/roblox-skills](https://github.com/RidhuanDEV/roblox-skills). Install either or both; the router hands Roblox work to `gamedev-router` when it is present.

## Configure

- Edit `shadow-monarch/GLOBAL.md` for your language, operating system and reply style.
- The auth rules use `your-org-sso` (`file:../sdk/sso-client`) as an example of an internal SDK that must not be swapped for a public look-alike. Put your own name there.
- `mcp-servers/` holds optional `shadow-api`, `shadow-db` and `shadow-handoff` servers; register them with the path to your checkout.

## License

MIT for original content. Borrowed files keep their own licences and are not covered by the MIT grant; the OWASP cheat sheets are CC BY-SA 4.0. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
