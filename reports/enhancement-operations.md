# Batch 3 operational review

The 12 owners below start from 5d2bffd after the review of 1ecb336. See [the baseline](enhancement-baseline-20261212.md) for finding locations. Status is IMPLEMENTED with bounded local probes. Each owner has an additional offline evaluation scenario. The proposed scenarios describe expected outcomes and do not constitute executed live evidence.

| Owner | Implemented and observed | Not measured |
|---|---|---|
| shadow-sec | 17 Python tests. DNS and peer evidence, forbidden IP families, CSP effective directives, nonce and digest lengths, framing | Runtime DNS, TLS peer pinning, browser CSP and redirect behavior |
| shadow-pentest | 6 Python tests. Versioned static scope, clock fixture, loopback service identity, origin and window checks | No network traffic or runtime aggregate rate enforcement. An independent shared limiter is required before active use |
| shadow-ops | 18 verifier and 4 template tests. Stage inheritance, target selection, effective JSON, service-specific controls, dependency and health probe | No Docker renderer or image runtime. Raw YAML support is a limited fixture subset. Supply a rendered active profile |
| shadow-test | 3 Python tests and 7 PowerShell cases. Native exit 7 survives cleanup failures, readiness timeout, failed cleanup and foreign ledger | No Docker daemon, real teardown, real commit or crash durability |
| shadow-uat | 6 Python tests. Discriminating datasets, tenant membership, explicit empty results, independent RTM and sign-off conditions | Single equality filter over complete rows only. Ordered, compound and paginated comparisons need independent proof. No business owner contacted |
| shadow-release | 3 Python tests including built-in probes. SemVer ordering, distinct artifact digests, subject and expiry checks, numeric 5xx delta and control samples | No real rollout, evidence authenticity, latency or cohort telemetry |
| shadow-supplychain | 18 Python tests. Trusted tuple, exact source and build parameters, inventory hashes, current scoped waiver receipt | Synthetic receipts only. Live signature, revocation authority and raw inventory normalization belong to trusted CI |
| shadow-maintain | 5 Python tests. Digest-bound compatibility across eight dimensions, independent flag propagation evidence | No rollback or live containment |
| shadow-resilience | 2 Node tests. Deterministic epoch, late completion, single probe, timeout, unknown and business rejection | No distributed breaker or real dependency |
| shadow-observe | 6 Python tests. Collector versus end-to-end retention, loss counters, 28-day budget and static PromQL selector checks | promtool unavailable. Counter reset, low traffic, partial scrape and collector delivery still require runtime checks |
| shadow-privacy | 14 Python tests. Unrelated redaction words cannot hide raw identifiers. Project encryption and DPIA criteria distinguished | Single-line heuristics. No real serializer, dataflow analysis or legal sign-off |
| shadow-video | 2 Node tests. Mocked route, origin, redirect and regular-file upload policy. Template now isolates variables per run and keeps screenshots and traces private | No installed template dependencies, typecheck, live Playwright, real symlink fixture, media export or sentinel inspection. All HTTP redirects and WebSockets are blocked including same-origin redirects. Static files must share the staging origin |

## Reproduction

Executed from repository root using the existing Python, Windows PowerShell and Node. Python suites ran individually under bounded_exec.py with timeout 22 and idle-timeout 12. Node and PowerShell used 20 and 10 seconds respectively. Observed 100 Python tests, 4 Node tests and 7 PowerShell cases passing.

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
foreach ($suite in 'test_appsec*.py','test_tenant*.py') {
    python shadow-monarch/scripts/bounded_exec.py --timeout 22 --idle-timeout 12 -- python -B -m unittest discover -s shadow-sec/tests -p $suite
}
foreach ($owner in 'pentest','test','uat','release','supplychain','maintain','observe','privacy') {
    python shadow-monarch/scripts/bounded_exec.py --timeout 22 --idle-timeout 12 -- python -B -m unittest discover -s "shadow-$owner/tests"
}
python shadow-monarch/scripts/bounded_exec.py --timeout 22 --idle-timeout 12 -- python -B -m unittest discover -s shadow-ops/tests -p 'test_ops*.py'
python shadow-monarch/scripts/bounded_exec.py --timeout 22 --idle-timeout 12 -- python -B -m unittest discover -s shadow-ops/tests -p test_reference_templates.py -k TemplatePolicyTests
python shadow-monarch/scripts/bounded_exec.py --timeout 20 --idle-timeout 10 -- node --test shadow-resilience/tests/circuit_breaker.test.mjs shadow-video/tests/destinations.test.mjs
python shadow-monarch/scripts/bounded_exec.py --timeout 20 --idle-timeout 10 -- powershell -NoProfile -File shadow-test/tests/test_owned_suite.ps1
```

The scoped git diff whitespace check passed. The explicit static scan with `python shadow-quality/scripts/shadow_gate.py --repo . --probes-verified --files $files` covered the 76 changed or new owner files from git status. It returned SCAN_PASS with zero blockers and one MEDIUM naming finding for `shadow-resilience/scripts/circuit_breaker.ts`. No files were moved. Node reported a module type warning for the standalone TypeScript example. No dependency, global installation or live service changes were made.

Primary references applied to the local review include [UU PDP article 34](https://peraturan.bpk.go.id/Download/224884/UU_Nomor_27_Tahun_2022.pdf#page=15) and [Playwright Route.fetch](https://playwright.dev/docs/api/class-route#route-fetch).
