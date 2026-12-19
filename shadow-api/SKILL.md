---
name: shadow-api
description: "Use when designing backend API endpoints, OpenAPI contracts, errors, uploads, and idempotency. Not for partner webhooks (/shadow-integrate)."
---

# Shadow API (`/shadow-api`) — Backend API Design, Contract Governance & Real Testing

Use this skill whenever the **Monarch** creates, modifies, documents, versions, or tests backend API endpoints, synchronizes OpenAPI/Swagger specs and client collections via **`shadow_api` MCP**, or hardens pagination, idempotency, uploads, and multi-protocol transports.

## 1. Step 0 — Authoritative Ownership Discovery (`shadow_api` MCP First)

Pass the owning service's `projectRoot` and target protocol to read-only `discover_api_artifacts` BEFORE changing any endpoint, spec, or collection (or inspect the same repository evidence directly when MCP is unavailable). Check `coverage`, `conflicts`, `unresolvedReferences`, and `sourceOfTruth.verified`:
- **Code-First:** Update routes/DTOs/decorators in code and regenerate via the established workflow — **never manually edit generated output**.
- **Contract-First:** Update the authoritative OpenAPI 3.1 / TypeSpec / AsyncAPI / GraphQL / `.proto` contract and validate with native tooling — **never create competing duplicate specs**.
- **Viewers & Collections:** Trace Swagger UI / Scalar / Redoc to its source spec. Preserve existing Bruno/Postman/Insomnia tests, auth, and environments (`sync_postman_collection` initializes a new collection ONLY on explicit Postman intent and refuses overwrites).
- **Generic Doc Request Stop Gate:** If no maintained API doc workflow exists and the user asks generically (e.g., `"Buatkan dokumentasi API"`), ask immediately via the interactive question tool (Markdown reference vs checked-in OpenAPI 3.1 vs Postman/Bruno collection) and wait before creating persistent files.

## 2. Core API Engineering Workflow & Non-Negotiables

For every multi-write mutation load references 04 and 09 together. Preserve the original key across unknown commits and reconcile on the authoritative database.

1. **Contract-First Hygiene & RFC 9457 Project Profile:** Enforce accurate RFC 9110 statuses + `application/problem+json` (`type`, `title`, `status`, `detail`, `instance`, `requestId`) with zero raw SQL/ORM/stack-trace leaks; serialize via explicit Response DTOs (anti-BOPLA).
2. **Idempotency & Bounded Pagination:** Require tenant-scoped `Idempotency-Key` (`payload_sha256` -> `422`, in-flight -> `409`, replay -> stored response) on retryable `POST` order/payment routes; enforce keyset/cursor pagination with unique tie-breakers and hard `limit <= 100`.
3. **Zero-Breakage Evolution & Verified Sync:** Check diffs with `compare_openapi_drift` / `api_contract_verifier.py --check-breaking-diff`, emit RFC 9745 `Deprecation: @<unix>` + RFC 8594 `Sunset` headers on deprecated routes, and verify official SDKs + structured JSON wide-event logging (`BACKEND.md §12`).
4. **Bounded Real Verification & Cleanup (`Rule #29`):** Exercise only affected routes on a verified local service via `test_api_endpoint` / bounded `run_api_collection`. If this task spawned a temporary local server solely for verification, stop that exact tracked PID (`resource_cleanup.py --cleanup-owned`) on exit without touching sibling workspace servers.

## Habits to drop

Each row is a default that looks reasonable and fails. The last column opens the module with the evidence and the code.

| Default habit | Do this instead | Open |
| :--- | :--- | :--- |
| Editing a generated `swagger.json` by hand, or starting a `postman_collection.json` when the team uses Bruno `.bru` files | Trace and update the one authoritative source, regenerate with the established tooling, and keep collections in the team's existing format | [01](references/01-api-contract-lifecycle-and-openapi.md) |
| Missing or duplicate `operationId`s | Keep them unique and stable (`listOrders`, `createOrder`) and enforce that in CI with `api_contract_verifier.py` | [01](references/01-api-contract-lifecycle-and-openapi.md) |
| `400` or `500` for every error, or an error wrapped in `200 OK` | Use accurate RFC 9110 status codes with `Content-Type: application/problem+json` (`RFC 9457`) | [02](references/02-rest-http-semantics-and-rfc9457-errors.md) |
| An internal error with no `requestId` or `traceId` | Put `requestId` in the problem body and in the `X-Request-Id` response header | [02](references/02-rest-http-semantics-and-rfc9457-errors.md) |
| `ORDER BY created_at DESC` with no unique tie-breaker | Pair a non-unique sort column with the primary key: `(created_at DESC, id DESC)` | [03](references/03-pagination-filtering-and-sorting.md) |
| A malformed base64 cursor that ends in HTTP `500` | Validate the decoded cursor strictly and return RFC 9457 `400 Bad Request` (`invalid-cursor`) | [03](references/03-pagination-filtering-and-sorting.md) |
| Generating the `Idempotency-Key` on the server | Have the client generate a UUIDv4 or v7 key once per user intent and resend the same header on every retry | [04](references/04-idempotent-mutations-and-concurrency.md) |
| Replaying the cached `201` when the same `Idempotency-Key` arrives with a different amount | Compare `payload_sha256` and fail loudly with `422 Unprocessable Content` | [04](references/04-idempotent-mutations-and-concurrency.md) |
| A `DataLoader` created at module scope | Create it per request inside the request context, scoped to `actor.tenantId` | [05](references/05-multi-protocol-graphql-grpc-trpc.md) |
| Reusing the tag of a deleted `.proto` field | Mark it `reserved 4;` and give the new field a fresh tag number | [05](references/05-multi-protocol-graphql-grpc-trpc.md) |
| Trusting `file.mimetype === 'image/png'` from the browser | Verify magic bytes (`detectMagicFileKind`) on the server, and serve user files from a separate sandbox domain with `Content-Disposition: attachment` and `X-Content-Type-Options: nosniff` | [06](references/06-uploads-presigned-urls-and-lro.md) |
| Returning `200 OK` from an async export before the file exists | Return `202 Accepted` with `Location: /api/v1/jobs/:id` and let the client poll a status that moves from `QUEUED -> PROCESSING` to a final state | [06](references/06-uploads-presigned-urls-and-lro.md) |
| Using the raw `X-Forwarded-For` header for IP rate limits | Set the exact `trust proxy` hop count for your load balancer, and key authenticated limits on the verified `tenantId`/`userId` | [07](references/07-rate-limits-auth-boundaries-and-observability.md) |
| Access logs with the full URL, such as `/api/v1/verify?token=eyJ...`, or the raw `req.headers` | Log the route template (`/api/v1/verify`) and strip query tokens and sensitive headers at the logger root | [07](references/07-rate-limits-auth-boundaries-and-observability.md) |
| `Deprecation: true`, or removing an endpoint silently with `404 Not Found` | Send `Deprecation: @<unix_timestamp>`, `Sunset: <IMF-fixdate>` and `Link: <guide>; rel="sunset"`, track live callers, then return `410 Gone` with a migration URL | [08](references/08-versioning-deprecation-and-contract-testing.md) |
| Server unit tests only, with no consumer contract tests | Run an OpenAPI breaking diff (`compare_openapi_drift` or `api_contract_verifier.py`) plus consumer contract tests (`Pact` or typed client fixtures) on every API PR | [08](references/08-versioning-deprecation-and-contract-testing.md) |

## 3. Deterministic Verification CLI & Scenario Benchmarks

Run offline checks (`L0`/`L1`) before claiming `VERIFIED-LOCAL`:
Paths in these commands start at the skills folder. From a project, put that folder in front, for example `python "<skills>/shadow-api/scripts/..."`, and keep data paths relative to the project.

```powershell
python "shadow-api/scripts/api_contract_verifier.py" --self-test
python "shadow-api/scripts/api_contract_verifier.py" --check-problem-json path/to/error.json
python "shadow-api/scripts/api_contract_verifier.py" --check-openapi-contract path/to/openapi.json
python "shadow-api/scripts/api_contract_verifier.py" --check-breaking-diff path/to/v1.json path/to/v2.json
python -m unittest discover -s "shadow-api/tests" -v
```
Graded specialist scenarios live in [evaluations.md](evaluations.md) (10 scenarios covering idempotent timeout retry during v1->v2 migration, Code-First ownership, RFC 9457 hygiene, cursor pagination, presigned uploads, GraphQL depth/DataLoader, and outbound webhook SSRF).

## Delivery chain (load what the endpoint touches)

| The endpoint | Also load |
| :--- | :--- |
| Reads or writes a table, or needs an index or migration | `/shadow-db`, `/shadow-data` |
| Has an actor, tenant or object ownership | `/shadow-auth` |
| Moves money or stock, retries, or publishes a message | `/shadow-concurrency` and [the end-to-end mutation](references/09-critical-mutation-end-to-end.md) |
| Is read-heavy or cached | `/shadow-cache` |
| Calls a dependency that can be slow or down | `/shadow-resilience` |
| Accepts files or is publicly exposed | `/shadow-sec` |

Implementation is finished with tests (`/shadow-test`), not with the handler.

## Reference Guide

Load **only** the 1–2 modules matching the active subtask (never load all 8 at once):

| Task / Scenario | Tier | Load Reference |
| :--- | :--- | :--- |
| Code-First vs Contract-First ownership, `shadow_api` MCP discovery, OpenAPI 3.1 & collections | CORE | [references/01-api-contract-lifecycle-and-openapi.md](references/01-api-contract-lifecycle-and-openapi.md) |
| RFC 9110 HTTP status semantics, RFC 9457 `application/problem+json` & zero stack/SQL leaks | CORE | [references/02-rest-http-semantics-and-rfc9457-errors.md](references/02-rest-http-semantics-and-rfc9457-errors.md) |
| Keyset/cursor pagination with tie-breakers, `limit <= 100` bounds & allowlisted sort/filters | CORE | [references/03-pagination-filtering-and-sorting.md](references/03-pagination-filtering-and-sorting.md) |
| Tenant-scoped `Idempotency-Key` (`409`/`422`/replay), transactional ledger & `If-Match` CAS | CORE | [references/04-idempotent-mutations-and-concurrency.md](references/04-idempotent-mutations-and-concurrency.md) |
| GraphQL (per-request DataLoader, depth/cost limits), gRPC/Protobuf (`reserved`), ConnectRPC & tRPC | ADVANCED | [references/05-multi-protocol-graphql-grpc-trpc.md](references/05-multi-protocol-graphql-grpc-trpc.md) |
| Presigned S3/R2 uploads, magic-byte validation, `202 Accepted` LRO & SSRF-safe signed webhooks | ADVANCED | [references/06-uploads-presigned-urls-and-lro.md](references/06-uploads-presigned-urls-and-lro.md) |
| Tiered rate limits (`RateLimit-*`), explicit Response DTOs, wide-event logging & server cleanup | OPERATIONAL | [references/07-rate-limits-auth-boundaries-and-observability.md](references/07-rate-limits-auth-boundaries-and-observability.md) |
| Additive evolution, RFC 9745 `Deprecation` / RFC 8594 `Sunset`, `v1 -> v2` coexistence & Pact/diff CI | OPERATIONAL | [references/08-versioning-deprecation-and-contract-testing.md](references/08-versioning-deprecation-and-contract-testing.md) |

| End-to-end critical mutation: idempotency, stock guard, outbox, audit and failure tests | CORE | [references/09-critical-mutation-end-to-end.md](references/09-critical-mutation-end-to-end.md) |
