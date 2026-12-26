# Enhancement checklist

Status: `[x]` done and verified locally, `[ ]` not done, `[~]` partly done or waiting on a decision. Updated 2026-12-08.

## Rules for every adoption

1. Clone into a temporary folder and read it as text first. A remote quarantine host is optional; if used, check free space first and retire the run afterwards.
2. Pin the commit and SHA-256. Text only by default; a script or a scanner-flagged file needs approval per file.
3. License must be present and compatible. No license, no adoption.
4. The borrowing skill states that this repository's rules win.
5. Measure routing before and after; a new skill gets its test requests written before its rule.

## Done

- [x] Additive installers, no recursive delete in scripts, guard rules, remote quarantine
- [x] `shadow-frontend` skill, component contract, raw-control checker, Inertia, video, asset licenses
- [x] Delivery chains: design, frontend, accessibility, browser; API; deploy
- [x] Routing: release, money and upload reviewers, fullstack, casual "UI UX"
- [x] Backend and DevOps guide updates, end-to-end mutation, single-VPS path
- [x] Vendor tool: script tier, approvals by digest, folder scope, no auto-update
- [x] Quarantine: retire runs, retention template, 80% CPU cap
- [x] Borrowed: Cloudflare security audit, Sentry skill scanner (`shadow-sec`)
- [x] Borrowed: Vercel React and composition (`shadow-frontend`), Supabase Postgres (`shadow-db`), Playwright CLI (`shadow-browser`)
- [x] Manual cross-agent evaluation guide (`evals/MANUAL-AGENT-EVAL.md`)

## Pentest

- [x] `shadow-pentest`: levels 0 to 2, scope gate that refuses unlisted hosts and production; no exploit tool shipped
- [ ] Level 2 engagement on a real staging system (needs the owner's scope file)

## Wave A

- [x] A1 `shadow-marketing` skill with 11 packs from `coreyhaines31/marketingskills`
- [x] A2 `blader/humanizer` under `antislop-copywriting`
- [x] A3 `anthropics/knowledge-work-plugins`: discovery, PMO, analytics, privacy, presales, FinOps
- [~] A4 Expo (5) and Callstack (3) under `shadow-mobile`; `bundle-analyze-js.md` held back (scanner flags a `javascript:` mention, needs approval)

## Wave B

- [x] B1 `stripe/ai` best practices under `shadow-integrate`
- [x] B2 `cloudflare/skills` (2) and `google/skills` (2) under `shadow-ops`, `shadow-finops`
- [x] B3 `grafana/skills` (5) under `shadow-observe`
- [x] B4 `resend/resend-skills` (2) under `shadow-email`
- [x] B5 `dbt-labs/dbt-agent-skills` (2) under `shadow-data`

All packs are text only, pinned by commit and SHA-256, and verified on 2026-12-08. Their content was scanned, not read line by line, and no agent run has shown yet that they are used.

## Not yet approved

- [ ] `obra/superpowers` (debugging, TDD) for `shadow-debug`, `shadow-test`
- [ ] `shadcn-ui/ui` skills for `shadow-frontend`
- [ ] `trailofbits/skills` (share-alike license) for `shadow-sec`
- [ ] `hashicorp/agent-skills` for `shadow-ops`
- [ ] `addyosmani/web-quality-skills`
- [ ] Upstream sources for consulting and architecture skills (not searched yet)

## Open enhancements

- [ ] Read the borrowed packs used most and trim the ones that never load
- [~] Casual Indonesian routing: held-out set 27/40 (was 24/40); first set 19/20 but optimistic. Next: use real misses from the manual evaluation
- [ ] Manual cross-agent evaluation results (owner runs it)
- [ ] Activate the `shadow_guard` hook in agent settings (owner decision)
- [ ] Install the retention template on the quarantine host (owner runs it)
- [ ] CPU limits for the services sharing the quarantine host, if the 80% rule covers the whole host
- [ ] Separate, disposable quarantine host
- [ ] `roblox-skills` review

## Rejected

- `remotion-dev/skills`, `better-auth/skills`: no license detected
- `hamelsmu/evals-skills`: archived
- `AgriciDaniel/claude-seo`: installers and hooks; `shadow-seo` already covers the need
- Autonomous exploit tools (Strix, Shannon, PentAGI): not copied into this repository
