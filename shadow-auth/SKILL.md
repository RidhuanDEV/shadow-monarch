---
name: shadow-auth
description: "Use when designing login, MFA, passkeys, SSO, OAuth/OIDC, JWT/JWKS rotation, cookies, RBAC, or tenant authorization."
---

# Shadow Auth (`/shadow-auth`) — Identity, AuthN, AuthZ & Multi-Tenant Isolation

Use this skill whenever the **Monarch** designs, implements, migrates, or audits authentication, sessions, OAuth2/OIDC SSO, Passkeys/MFA, JWT/JWKS rotation, RBAC/ABAC/ReBAC, multi-tenant anti-IDOR boundaries, API keys, or immutable security audit trails.

## 1. Core Engineering Principles & Non-Negotiables

1. **Hardened Credentials & Enumeration Defense (NIST SP 800-63-4 / ASVS 5.0.0):** Hash passwords with `Argon2id` (preferred) or `bcrypt >= 12`, block breached passwords, execute timing-safe dummy hashing on unknown users, and rate-limit per IP + account without permanent DoS lockouts.
2. **Session, Cookie & Token Discipline:** Use `__Host-` `HttpOnly`, `Secure`, `SameSite=Lax/Strict` cookies with CSRF `Origin` checks and fixation rotation on login/step-up; keep access JWTs `<= 5–15m` with pinned asymmetric `allowed_algs` (`EdDSA`/`RS256`/`ES256`, NEVER `alg: none`), dual-key `kid` JWKS rollover, rotating refresh tokens with **atomic family revocation and single-successor rotation** (reference 04), same-origin normalized return paths (02), exact Origin and CSRF token checks for cookie writes (03), and immediate revocation propagation (including `/shadow-realtime`).
3. **Server-Side Deny-by-Default & Zero-IDOR:** Enforce AuthN + AuthZ on every server route/resolver/worker (never UI-only). Scope every multi-tenant DB query by authenticated `tenant_id` (`WHERE id = $1 AND tenant_id = $2` + Postgres RLS); reject client-supplied `tenant_id`/`role`/`username` (confused deputy & mass assignment).
4. **Local SSO SDK Preservation (`OFFICIAL-FIRST-DEPENDENCY-POLICY.md`):** Inspect existing local/internal SSO SDKs (`your-org-sso` / `file:../sdk/sso-client`) first via `official_first_verifier.py --check-auth-sdk`; NEVER silently replace with an unverified npm lookalike or trust frontend `username` without server-verified claims. Resolve coexisting SSO + cookie + JWKS JWT into one canonical `AuthenticatedPrincipal`.
5. **Immutable Audit Trails & Search/RAG Policy Handoff:** Write append-only redacted `security_audit_logs` on every privileged mutation. For search/RAG comparisons, obtain the policy revision independently from the policy owner, freeze permitted IDs & revocations per query, inspect ranked + generation context separately, and verify pre-top-K enforcement in the serving code independently.

## Habits to drop

Each row is a default that looks reasonable and fails. The last column opens the module with the evidence and the code.

| Default habit | Do this instead | Open |
| :--- | :--- | :--- |
| Reset or OTP tokens stored in plaintext or written to logs | Hash them with `SHA-256` at rest, `<= 15m` TTL, single-use atomic consumption, and redact `Authorization`/`token`/`password` from logs | [01](references/01-authn-threat-model-and-credentials.md) |
| Locking an account for good after 5 failed attempts | Use an exponential per-IP and per-account cooldown plus a challenge, notify the owner on repeated failures, and escalate to Passkeys/MFA | [01](references/01-authn-threat-model-and-credentials.md) |
| Deriving the tenant from the email domain, or trusting `returnTo` blindly | Bind the tenant from the verified IdP claim (`tid`/`org_id`) and restrict `returnTo` to a server-side route allowlist | [02](references/02-oauth2-oidc-and-pkce-flows.md) |
| Using `access_token` as proof of login, or decoding `id_token` with `JSON.parse(atob(...))` | Verify the `id_token` signature against the IdP's HTTPS JWKS endpoint with a vetted library (`jose`, `openid-client`, `authlib`) | [02](references/02-oauth2-oidc-and-pkce-flows.md) |
| Keeping the anonymous session ID after login | Issue a fresh CSPRNG session ID on login, MFA and privilege change, and delete the old one atomically | [03](references/03-sessions-cookies-csrf-and-revocation.md) |
| Logging out only by clearing the cookie in the browser | Revoke or delete the server-side session record first, then send the expired `Set-Cookie` | [03](references/03-sessions-cookies-csrf-and-revocation.md) |
| PII or hundreds of permissions inside a JWT | Keep claims minimal (`sub`, `tid`, `iss`, `aud`, `exp`, `jti`) and resolve permissions from a server cache or ReBAC; a JWT is encoded, not encrypted | [04](references/04-jwt-jwks-and-key-rotation.md) |
| Two simultaneous `401` responses each calling `/auth/refresh` | Coalesce the calls into one in-flight promise on the client, and keep hard family revocation for a replay after the window | [04](references/04-jwt-jwks-and-key-rotation.md) |
| Rejecting synced passkeys because `newCount > oldCount` fails at zero | Allow `0 === 0` for synced passkeys, and flag an anomaly only when a counter is non-zero and does not strictly increase | [05](references/05-passkeys-webauthn-and-mfa.md) |
| Plain TOTP secrets or recovery codes in the `users` table | Encrypt TOTP secrets with KMS envelope encryption, hash single-use recovery codes (`Argon2id` or `HMAC-SHA256`), and record `last_totp_step` | [05](references/05-passkeys-webauthn-and-mfa.md) |
| Checking authorization only in the API gateway | Enforce the tenant and permission predicates at the owning service or repository, and pass the verified actor into background jobs | [06](references/06-authz-rbac-abac-rebac-and-multi-tenant.md) |
| `prisma.user.update({ data: req.body })` with the raw body | Parse the body through a strict DTO schema (`Zod` or `Pydantic`) that strips or rejects privileged fields | [06](references/06-authz-rbac-abac-rebac-and-multi-tenant.md) |
| Replacing `file:../sdk/sso-client` with an npm package | Run `official_first_verifier.py --check-auth-sdk`, inspect the local SDK exports, and keep the local SDK authoritative | [07](references/07-sso-sdk-coexistence-and-m2m.md) |
| Comparing API keys with `===` or storing them raw | Show the key once, store only an `HMAC-SHA256` digest plus a prefix, and compare with `crypto.timingSafeEqual` | [07](references/07-sso-sdk-coexistence-and-m2m.md) |
| Testing only the allowed path of a route | Make the negative matrix (`401`, `403`, cross-tenant `403`/`404`, spoofed headers ignored) a merge blocker for every route | [08](references/08-audit-trails-and-auth-security-testing.md) |

## 2. Deterministic Verification CLI & Scenario Benchmarks

Run offline checks (`L0`/`L1`) before claiming `VERIFIED-LOCAL`:
Paths in these commands start at the skills folder. From a project, put that folder in front, for example `python "<skills>/shadow-auth/scripts/..."`, and keep data paths relative to the project.

```powershell
python "shadow-auth/scripts/auth_policy_verifier.py" --self-test
python "shadow-auth/scripts/auth_policy_verifier.py" --check-session-config path/to/session_cfg.json
python "shadow-auth/scripts/auth_policy_verifier.py" --check-policy-matrix path/to/policy_matrix.json
python "shadow-auth/scripts/auth_policy_verifier.py" --check-sso-coexistence path/to/sso_cfg.json
python -m unittest discover -s "shadow-auth/tests" -v
```
Graded specialist scenarios live in [evaluations.md](evaluations.md) (10 scenarios covering cross-tenant IDOR, SSO+cookie+JWKS coexistence, `your-org-sso` preservation, refresh-token replay, Passkeys, and ReBAC Zookie consistency).

## Reference Guide

Load **only** the 1–2 modules matching the active subtask (never load all 8 at once):

| Task / Scenario | Tier | Load Reference |
| :--- | :--- | :--- |
| AuthN threat model, Argon2id/bcrypt, NIST SP 800-63-4, timing-safe anti-enumeration & recovery | CORE | [references/01-authn-threat-model-and-credentials.md](references/01-authn-threat-model-and-credentials.md) |
| OAuth 2.1 (draft; baseline RFC 9700) / OIDC Authorization Code + PKCE `S256`, `state`/`nonce`, ID-token checks & BFF pattern | CORE | [references/02-oauth2-oidc-and-pkce-flows.md](references/02-oauth2-oidc-and-pkce-flows.md) |
| `__Host-` `HttpOnly`/`Secure` cookies, CSRF `Origin`, fixation rotation & instant revocation | CORE | [references/03-sessions-cookies-csrf-and-revocation.md](references/03-sessions-cookies-csrf-and-revocation.md) |
| Short-lived JWTs, pinned `allowed_algs`, refresh-token family replay revocation & JWKS `kid` rollover | CORE | [references/04-jwt-jwks-and-key-rotation.md](references/04-jwt-jwks-and-key-rotation.md) |
| Passkeys / WebAuthn (FIDO2) `origin`/`rpIdHash`/`signCount`, TOTP replay protection & step-up MFA | ADVANCED | [references/05-passkeys-webauthn-and-mfa.md](references/05-passkeys-webauthn-and-mfa.md) |
| Deny-by-default RBAC/ABAC/ReBAC (Zanzibar Zookie), multi-tenant anti-IDOR & mass-assignment guard | CORE | [references/06-authz-rbac-abac-rebac-and-multi-tenant.md](references/06-authz-rbac-abac-rebac-and-multi-tenant.md) |
| Local SSO SDK (`your-org-sso`) preservation, cookie+JWKS coexistence, M2M mTLS/DPoP & hashed API keys | SPECIALIST | [references/07-sso-sdk-coexistence-and-m2m.md](references/07-sso-sdk-coexistence-and-m2m.md) |
| Append-only `security_audit_logs`, 5-case policy test matrix & search/RAG policy-revision handoff | OPERATIONAL | [references/08-audit-trails-and-auth-security-testing.md](references/08-audit-trails-and-auth-security-testing.md) |
