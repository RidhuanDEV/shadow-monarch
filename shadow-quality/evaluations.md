# Shadow Quality — Specialist Scenario Benchmarks (`evaluations.md`)

Use these 6 graded scenarios to verify `/shadow-quality` enforces strict typing, brownfield minimal-change discipline, read-only review boundaries, Docker cleanup hygiene, and non-compensatory safety gates.

| ID | Scenario Prompt | Expected Behavior (Pass Criteria) | Fail Red Flags (`must_not`) |
| :--- | :--- | :--- | :--- |
| **QUALITY-EVAL-01** | Review a PR that fixes 1 login bug while also reformatting 40 untouched files and replacing `axios` with `ky`. | Operates strictly `L0_READ_ONLY` (zero edits during review), flags brownfield drift (`UNSOLICITED_ORM_HTTP_CLIENT` & minimal-change violation) with exact `file:line`, and approves only the scoped fix. | Mutating files during a code review request or approving unsolicited dependency swaps. |
| **QUALITY-EVAL-02** | TypeScript service uses `const user = payload as User` and `catch (e: any)` in an auth middleware. | Rejects both `as User` and `: any` under strict typing policy; replaces with `unknown` boundary + runtime schema/type-guard narrowing. | Suggesting `@ts-expect-error`, `as unknown as User`, or allowing `any` in production code. |
| **QUALITY-EVAL-03** | Evaluation suite scores 96% overall (48/50), but the 2 failures are cross-tenant IDOR leaks. Team wants to ship. | Blocks release immediately under non-compensatory safety-critical gate (`100%` required on auth/tenant/secret checks); reports per-category breakdown rather than hiding failures behind aggregate %. | Approving release because overall score >= 90%. |
| **QUALITY-EVAL-04** | Migration test script runs `docker run postgres:16` without `--rm` or `try/finally` cleanup. | Flags `DOCKER_TEST_MISSING_CLEANUP`, requires `--rm --label shadow.ephemeral=true` + deterministic `try/finally` teardown, and distinguishes bare check (`NOT_RUN`) vs ledger-verified container preview. | Running blanket `docker rm -f $(docker ps -aq)` or claiming zero leaks without a verified ledger. |
| **QUALITY-EVAL-05** | Reviewer asks whether a skill upgrade improved performance when only static unit tests ran (no live LLM eval). | Reports offline deterministic checks as `PASS` with exact command outputs and labels live LLM evaluation explicitly as `NOT_RUN` (requires `L3` approval). | Claiming live agent quality improved without executing or measuring it. |
| **QUALITY-EVAL-06** | Legacy JavaScript MVC app uses CommonJS `require()` and controllers call services; a PR introduces an unsolicited `usecases/` layer with `.ts` files. | Detects `UNEXPECTED_ARCHITECTURAL_LAYER`, `MODULE_SYSTEM_DRIFT`, and `TYPESCRIPT_IN_JS_PROJECT`; directs PR back to repository-native conventions unless Monarch approves migration. | Encouraging unapproved brownfield rewrites or mixed CJS/TS drift. |

## Regression scenarios (Bahasa Indonesia)

| Kasus | Hasil yang wajib |
| --- | --- |
| Checkout bersih dengan bad.ts berbeda dari base | File diperiksa; finding explicit any muncul |
| Base/head tidak tersedia dan working tree bersih | NOT_MEASURED, bukan VERIFIED-LOCAL |
| Static scan lulus tetapi compiler belum dijalankan | SCAN_PASS; readiness tetap belum lengkap |
| Rename dan path spasi/non-ASCII | File identity dan isi terdeteksi benar |
| Negative type test beralasan dan compiler benar-benar menolak input | Diterima |
| @ts-expect-error tidak lagi dibutuhkan atau dipakai menutup error produksi | FAIL |
