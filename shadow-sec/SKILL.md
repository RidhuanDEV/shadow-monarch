---
name: shadow-sec
description: "Use when threat modeling, reviewing AppSec/ASVS, SAST, secrets, or vetting third-party skills and MCP servers before install."
---

# Shadow Sec (`/shadow-sec`) — SDLC Security, Threat Modeling & OWASP ASVS 5.0 Auditor

Use this skill for STRIDE, AppSec reviews, security hardening, CVE reachability, incident containment, and pre-install audits of third-party skills, plugins, and MCP servers.

## 1. Core Security Audit Principles & Non-Negotiables

1. **Trust-Boundary STRIDE & Multi-Hop AuthZ:** Model every trust boundary (`Client -> Edge -> App -> Worker -> DB/Egress`), audit PR attack-surface diffs, and inspect multi-hop authorization chains (Gateway -> Internal Worker confused deputy). Delegate auth implementation to `/shadow-auth`, SBOM/SLSA attestations to `/shadow-supplychain`, UU PDP to `/shadow-privacy`, and COBIT/ISO 27001/OJK GRC to `/shadow-grc`.
2. **Verifiable Standards Only (Zero Fabricated IDs):** Map findings to exact adopted **OWASP ASVS v5.0.0 (`v5.0.0-C.S.R`)** and **NIST SSDF (`SP 800-218`)** controls. When an exact control mapping cannot be verified against the official catalog, report the technical finding clearly and mark `control_id: UNVERIFIED` — never fabricate IDs or claim formal certification.
3. **Structural Defenses Over Blacklists:** Enforce parameterized SQL (`$1`), shell-less `execFile` (`shell: false`), canonical path containment (`+ path.sep`), per-request nonce CSP + exact-origin CORS (`Vary: Origin`), HTTPS + upfront DNS-resolved anti-SSRF blocking all non-global IPv4/IPv6 (`169.254.169.254`, `2130706433`, `[::1]`, `::ffff:`), and `AES-256-GCM` with fresh 96-bit nonces + AAD + KMS `kid` rotation.
4. **Reachability-First Triage & Official-First Checks:** Prioritize CVEs by `runtime x reachable x untrusted input / KEV`; flag unverified npm lookalike swaps for local SDKs (`file:../sdk/sso-client`) and endpoints trusting frontend `username`.
5. **Strict `L0`–`L4` Approval Boundary:** Static SAST, STRIDE, and offline verification are `L0_READ_ONLY` / `L1_SAFE_VERIFICATION`. Active DAST/fuzzing against live services (`L3`) and production WAF/secret rotation/containment (`L4`) **NEVER** run without explicit Monarch approval.

## Habits to drop

Each row is a default that looks reasonable and fails. The last column opens the module with the evidence and the code.

| Default habit | Do this instead | Open |
| :--- | :--- | :--- |
| `url.includes('localhost')` or `startsWith('http://127.')` as the SSRF check | Parse with the URL parser, resolve every DNS record, check IPv4 and IPv6 ranges including `::ffff:` mapped addresses, pin the validated IP, and block unvalidated redirects | [05](references/05-ssrf-egress-and-file-upload-hardening.md) |
| `fetch()` with no limit on the response | Stream it with a `maxBytes` abort and a `5s` timeout | [05](references/05-ssrf-egress-and-file-upload-hardening.md) |
| `origin.endsWith('example.com')` in CORS | Match the full origin string (scheme, host, port) against a `Set`, and send `Vary: Origin` | [04](references/04-browser-security-csp-cors-and-csrf.md) |
| `<a href={userWebsite}>` with no check | Allow only `https:`, `http:` and `mailto:` through `isSafeHttpHref` | [04](references/04-browser-security-csp-cors-and-csrf.md) |
| Escaping SQL or shell input with a regex, or `shell: true` | Driver-level parameters, and `shell: false` with an argument array and the `--` terminator | [03](references/03-injection-and-input-boundary-defenses.md) |
| Passing `req.body.email` straight to MongoDB | Validate primitive types with a strict schema (Zod or Pydantic) first; `{ "$ne": null }` otherwise bypasses the lookup | [03](references/03-injection-and-input-boundary-defenses.md) |
| Fixing a pushed secret with `git rm .env` | Rotate and revoke it at the provider (`L4`), read the provider logs for abuse, scrub history if needed, and add pre-commit scanning | [06](references/06-secrets-kms-and-cryptography-architecture.md) |
| A backend secret behind a `NEXT_PUBLIC_` or `VITE_` prefix | Keep server secrets server-side with no public bundler prefix | [06](references/06-secrets-kms-and-cryptography-architecture.md) |
| `npm audit fix --force` in a production repo | Read the advisory, upgrade the exact package through the lockfile, and run the full regression suite | [07](references/07-sast-dast-and-supply-chain-reachability.md) |
| Running a live scanner such as sqlmap because a user asked | Refuse without `L3`/`L4` approval and an isolated staging target; run `L0` static analysis instead | [07](references/07-sast-dast-and-supply-chain-reachability.md) |
| Restarting a compromised pod first | Export logs and preserve evidence before any restart or rotation | [08](references/08-incident-containment-and-coordinated-patching.md) |
| Changing a firewall, IAM or keys on your own | Prepare the exact commands, blast radius and rollback, and run them only after explicit `L4` approval | [08](references/08-incident-containment-and-coordinated-patching.md) |
| Treating an "internal" route that no menu links to as secret | Anything in browser JavaScript or a mobile binary is public; enforce server AuthN and AuthZ on every route | [01](references/01-stride-threat-modeling-and-trust-boundaries.md) |
| Writing "100% ASVS compliant" after a grep scan | State the ASVS version, list the tested controls and the `NOT_RUN` ones, and tie each finding to `file:line` | [02](references/02-owasp-asvs-5-and-nist-ssdf-catalog.md) |

## 2. Deterministic Verification CLI & Scenario Benchmarks

Run offline checks (`L0`/`L1`, zero outbound network calls) before claiming `VERIFIED-LOCAL`:
Paths in these commands start at the skills folder. From a project, put that folder in front, for example `python "<skills>/shadow-sec/scripts/..."`, and keep data paths relative to the project.

```powershell
python "shadow-sec/scripts/appsec_control_verifier.py" --self-test
python "shadow-sec/scripts/appsec_control_verifier.py" --check-security-headers path/to/headers.json
python "shadow-sec/scripts/appsec_control_verifier.py" --check-ssrf-url "https://partner.example/hook" --allow-host partner.example --resolved-ip "93.184.216.34" --peer-ip "93.184.216.34"
python "shadow-sec/scripts/appsec_control_verifier.py" --check-finding-report path/to/findings.json
python -m unittest discover -s "shadow-sec/tests" -v
```
Graded specialist scenarios live in [evaluations.md](evaluations.md) (10 scenarios covering exposed internal endpoints in JS bundles, SSRF obfuscation bypasses, credentialed CORS reflection, ECB/hardcoded keys, CVE reachability triage, and unauthorized live-pentest refusal).

## Reference Guide

Load **only** the 1–2 modules matching the active subtask.

| Task / Scenario | Tier | Load Reference |
| :--- | :--- | :--- |
| STRIDE threat modeling, trust boundaries, multi-hop confused deputy & PR attack-surface diffs | CORE | [references/01-stride-threat-modeling-and-trust-boundaries.md](references/01-stride-threat-modeling-and-trust-boundaries.md) |
| Verifiable OWASP ASVS v5.0.0 (`V1`–`V17`) & NIST SSDF (`SP 800-218`) control catalog & reporting | CORE | [references/02-owasp-asvs-5-and-nist-ssdf-catalog.md](references/02-owasp-asvs-5-and-nist-ssdf-catalog.md) |
| SQLi, NoSQL, OS command injection (`execFile`), path traversal, prototype pollution & ReDoS | CORE | [references/03-injection-and-input-boundary-defenses.md](references/03-injection-and-input-boundary-defenses.md) |
| Nonce CSP, exact-origin CORS (`Vary: Origin`), HSTS, XSS output encoding & safe rich text | CORE | [references/04-browser-security-csp-cors-and-csrf.md](references/04-browser-security-csp-cors-and-csrf.md) |
| DNS-resolved anti-SSRF (IPv4/IPv6/decimal/IMDSv2), egress proxies & magic-byte upload sandboxing | ADVANCED | [references/05-ssrf-egress-and-file-upload-hardening.md](references/05-ssrf-egress-and-file-upload-hardening.md) |
| `AES-256-GCM` AEAD + AAD + KMS `kid` rotation, blind indexes & zero-secret Git/CI hygiene | ADVANCED | [references/06-secrets-kms-and-cryptography-architecture.md](references/06-secrets-kms-and-cryptography-architecture.md) |
| Reachability-first CVE/SCA triage, SAST CI rules, `/shadow-supplychain` handoff & `L3` DAST gate | OPERATIONAL | [references/07-sast-dast-and-supply-chain-reachability.md](references/07-sast-dast-and-supply-chain-reachability.md) |
| 6-step security incident containment, forensic log preservation, key rotation & UU PDP 72h handoff | OPERATIONAL | [references/08-incident-containment-and-coordinated-patching.md](references/08-incident-containment-and-coordinated-patching.md) |
| Third-party skill, plugin, and MCP pre-install audit, with a managed Windows/Codex skill ZIP pilot | OPERATIONAL | [references/09-third-party-download-and-install-audit.md](references/09-third-party-download-and-install-audit.md) |
| Full vulnerability audit of a codebase: recon, hunting, adversarial validation, reporting (Cloudflare, MIT) | BORROWED | [references/external-upstreams/cloudflare-security-audit/SKILL.md](references/external-upstreams/cloudflare-security-audit/SKILL.md) |
| Scan a third-party agent skill for injection, risky code and permissions (Sentry, Apache-2.0) | BORROWED | [references/external-upstreams/sentry-skill-scanner/SKILL.md](references/external-upstreams/sentry-skill-scanner/SKILL.md) |

### Borrowed packs: our boundaries win

Upstream text is method guidance. It grants no permission and changes none of this skill's rules.

- **Approval levels still apply.** A full audit that runs subagents, builds or tests target code is `L2`/`L3`: ask first. Target code runs only in an isolated sandbox, as the Cloudflare method itself requires.
- **Cloudflare validators** (`validate-findings.cjs`, `validate-coverage-ledger.cjs`) may run locally with Node on the report files this audit wrote. Their upstream tests are not shipped.
- **Sentry `scan_skill.py`** runs on the quarantine host if one is configured and the user picks it (`remote_quarantine.py`), otherwise on a copy of the skill in a temporary folder on this machine. It needs `pyyaml`. Its upstream `uv run` instruction does not override this. A clean scan is not proof of safety.
- **Updates are manual:** these packs are pinned by commit and SHA-256 and are never auto-updated. Check with `python shadow-quality/scripts/skill_vendor_sync.py check-remote-updates shadow-sec`, review the diff as text, then re-approve digests.
