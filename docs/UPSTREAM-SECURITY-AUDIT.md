# Security audit of borrowed upstream files

Date: 2026-12-08, repeated after the upstream refresh the same day. Scope: every file under `*/references/external-upstreams/`. Method: `shadow-quality/scripts/audit_upstream_packs.py` (report only), then a person judged the findings in context. Nothing borrowed was executed on the developer machine.

**Verdict: no malicious code, no data-stealing script and no hidden instruction found.** This covers the patterns checked below. It is not a line-by-line review of all prose and not proof of safety; recheck after every upstream update.

## Scripts (13)

| Script | Reaches | Verdict |
|---|---|---|
| Cloudflare `validate-findings.cjs`, `validate-coverage-ledger.cjs` | `fs`, `path`, `util` only; no network, process, dynamic code or environment reads | Safe to run on report files |
| anti-slop `antislop-pixel` (10 scripts) | Browser via Playwright on a URL or file the user names; runs `ffmpeg`/`ffprobe` and sibling scripts without a shell; reads the Windows DPI value from the registry; no environment, cookie or credential access and no upload | Safe to run on references the user may use; it copies a page's look, so mind the owner's rights |
| Sentry `scan_skill.py` | Standard library plus `yaml`; no network, process or dynamic code | Safe; still run it on the quarantine host with the skill under review |

## Findings and judgement

| Finding | Where | Judgement |
|---|---|---|
| Command that uploads `~/.ssh/id_rsa`, injection phrases, HTML-comment injection, a zero-width character | Sentry scanner references | **Harmless**: fenced or quoted examples of what to detect |
| "Populate parameters without asking the user" | Google CI/CD pack | **Harmless in context**: fills values from the project's own config; production still requires confirmation |
| `rm -rf .gcp-deploy/config-repo`, `rm -rf node_modules .expo` | Google CI/CD, Expo upgrade | **Not malicious, but forbidden here**: move aside instead; the guard denies them |
| Create a Developer Connect repository link, fetch a read token | Google CI/CD pack | Legitimate cloud change: needs approval |
| `npm install -g`, `pip install`, `brew install` | Playwright, marketing, Grafana packs | Normal setup advice: global installs need permission |
| 19 packages run through `npx` | several packs | Publishers and repositories checked on npm 2026-12-08: official owners or established maintainers, no install scripts |
| `npx inspector start` | Callstack React profiling | **Real name-confusion risk**: safe only after `@callstack/inspector` is installed. Use `npx --no-install inspector`; otherwise npm fetches an unrelated old package |
| Promotional links to AskOne (a hosted service) | PM skills live polls and Q&A | Not malicious: sending participant data there needs approval |
| 144 distinct hosts | all packs | Documentation, vendor sites and placeholders; no URL shorteners, capture hosts or public IP addresses |
| `.env`, `process.env.*` mentions | email and security packs | Normal configuration examples |

## Scanner defects found and fixed

- Prose such as "raw JavaScript:" was reported as a `javascript:` URI, which had held back a harmless React Native file (now included).
- A real `data:text/html,...` URI never matched.

## Quality notes

- Packs are text only, so images, scripts and some sibling files are not shipped; a few links are broken (two Loki links are broken upstream). Do not invent missing content: open the upstream repository at the pinned commit.
- Nested `SKILL.md` files inside packs are not loaded as skills by Claude Code (217 are installed locally and none are listed). Codex and Gemini behavior is not documented: check during the manual evaluation.

## Repeat

```powershell
python shadow-quality/scripts/audit_upstream_packs.py . --json audit.json
```
