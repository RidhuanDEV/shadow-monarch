---
name: shadow-maintain
description: "Use when responding to production outages, SEV triage, Harwat SLA, postmortems, or surgical hotfixes. Not for planned rollout (/shadow-release)."
---

# Shadow Maintain (`/shadow-maintain`) — Post-Production Maintenance (Harwat), Incident RCA & SLA Governance

Use this skill after go-live during the warranty or **Pemeliharaan & Perawatan (Harwat / OMKT)** phase to manage production incidents, hotfixes, dependency patching, and monthly SLA reporting.

---

## 1. Severity Classification & SLA Response Matrix

| Severity | Definition | Response / Triage Target | Mitigation / Hotfix Target |
| :--- | :--- | :--- | :--- |
| **P0 / Sev-1 (Critical Outage)** | Production down, login/payment/core workflow completely blocked, or active security/data breach. | `< 15 minutes` | Rollback or hotfix within `< 1–2 hours` |
| **P1 / Sev-2 (Major Degradation)** | Core feature broken for a subset of users/tenants with no easy workaround, or severe latency spike. | `< 30 minutes` | Fix deployed within `< 4–8 hours` |
| **P2 / Sev-3 (Moderate Bug)** | Non-critical bug or edge case with an operational workaround available. | `< 4 business hours` | Scheduled in next regular patch release (`< 3–5 days`) |
| **P3 / Sev-4 (Minor / Cosmetic / Enhancement)** | UI alignment, wording tweak, or minor UX improvement. | Next backlog grooming | Scheduled in monthly maintenance sprint |

---

## 2. Production Hotfix Protocol (Zero-Regression Emergency Fix)

When a `P0` or `P1` bug requires an urgent production fix:
1. **Stabilize**. Timestamp impact and preserve evidence. Check whether the last known good artifact can read current writes, schema and queued events. With incident commander approval, select a tested rollback if compatible, otherwise contain via an existing flag or pause the affected writer and plan a forward fix. Record owner, abort condition and customer recovery signal.
2. **Reproduce & Pinpoint Root Cause**: Trace using `requestId` logs (`/shadow-observe`) and hand off causal diagnosis, minimal reproduction, and red-before/green-after hypothesis falsification to **`/shadow-debug`** (never treat a single log line as proven root cause).
3. **Minimal Surgical Patch + Regression Test**:
   - Write the smallest possible fix on a clean hotfix branch (`fix/hotfix-<issue>`).
   - **Mandatory**: Add a regression test (`/shadow-test`) that fails without the fix and passes with the fix so the exact bug can never return silently.
4. **Verify & Document in Maintenance Log**:
   - Record the commit SHA, before/after evidence screenshots, and resolution summary for the monthly **Laporan Harwat** (`/shadow-doc`).

---

## 3. Blameless Incident Postmortem (RCA Template)

After every `P0` or `P1` incident, generate `docs/incidents/RCA-YYYY-MM-DD-<slug>.md`:
- **Incident Summary & Customer Impact** (Duration, affected requests/tenants, error budget consumed).
- **Timeline (UTC / WIB)** (Detection time, escalation, mitigation applied, full recovery verified).
- **Root Cause & 5-Whys Analysis** (Focus on systemic/architectural gaps, never blaming individuals).
- **What Went Well vs What Went Wrong** (Why didn't automated tests or staging catch it?).
- **Corrective & Preventive Action Items** (Concrete tasks with owner and priority: e.g., new alert rule, DB constraint, regression test).

---

## 4. Routine Preventive Maintenance Checklist (Monthly Harwat Cycle)
- **Corrective Maintenance**: Resolving reported bugs/tickets with commit & screenshot evidence.
- **Adaptive Maintenance**: OS/runtime security patches, expiring TLS certificate checks, third-party API adjustments.
- **Perfective Maintenance**: Slow query index tuning (`/shadow-db`), disk/log cleanup, dependency security updates (`npm/pip/composer audit`), and monthly restore drill (`/shadow-resilience`).

**Rollback helper** `python "shadow-maintain/scripts/rollback_decision.py" --assess incident.json` checks both digests, compatibility and approval independently of flag propagation. Follow the action matrix in reference 01. Expand-only migrations alone cannot qualify a binary rollback.

Paths in these commands start at the skills folder. From a project, put that folder in front, for example `python "<skills>/shadow-maintain/scripts/..."`, and keep data paths relative to the project.

## Reference Guide

Load every module the task touches; there is no numeric limit. Skip modules unrelated to the task.

| Task / Scenario | Load Reference |
| :--- | :--- |
| `SEV1`–`SEV4` SLA Triage, Evidence Preservation Before Restarts & 3-Point Rollback Compatibility Gate | [references/01-severity-sla-triage-and-containment.md](references/01-severity-sla-triage-and-containment.md) |
| Surgical Hotfix Minimalism, Red-Before-Green Regression Proof & Post-Hotfix Back-Merge Sync | [references/02-surgical-hotfix-and-regression-gates.md](references/02-surgical-hotfix-and-regression-gates.md) |
| Blameless 5-Why Postmortem (RCA), Verifiable CAPA Controls & Monthly Harwat / OMKT Maintenance Cycle | [references/03-blameless-rca-capa-and-monthly-harwat.md](references/03-blameless-rca-capa-and-monthly-harwat.md) |
| Specialist Evaluation Suite & Behavioral Red Flags | [evaluations.md](evaluations.md) |
