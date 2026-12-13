---
name: shadow-modernize
description: "Use when assessing legacy systems, business-rule archaeology, or Strangler Fig versus rewrite TCO. Not for scoped refactors (/shadow-refactor)."
---

# `/shadow-modernize` — Technical Due Diligence & Migration Intelligence

Use this skill whenever the **Monarch** invokes `/shadow-modernize`, audits an inherited/legacy codebase or vendor system, performs M&A/handover technical due diligence, or evaluates **Strangler Fig Refactor vs Rewrite** modernization economics.

Integrates with [`shadow-monarch/reference/CONSULTING-INTELLIGENCE-CORE.md`](../shadow-monarch/reference/CONSULTING-INTELLIGENCE-CORE.md) and deep methodologies:
- [`methodologies/TECHNICAL-FORENSICS-AND-MIGRATION-ECONOMICS.md`](methodologies/TECHNICAL-FORENSICS-AND-MIGRATION-ECONOMICS.md) — 8-Area Technical Due Diligence, Multi-Dimensional Risk Vectors with Evidence Confidence, Business-Rule Archaeology, and Migration Economics (coexistence & transition cost).
- [`playbooks/DUE-DILIGENCE-AND-CUTOVER-TEMPLATES.md`](playbooks/DUE-DILIGENCE-AND-CUTOVER-TEMPLATES.md) — System Archaeology Report, Technical Risk Register, Migration Dependency Map, Modernization Business Case, Cutover Plan, and Rollback Playbook.

---

## 1. Execution Contract (Never Produce Opaque Single Tech-Debt Scores)

1. **Read-Only Forensics by Default**: Inspect repositories, schemas, dependency lockfiles, CI/CD, and operational telemetry read-only, recording `SHA-256` evidence digests and explicit **access limitations** (e.g., no prod telemetry or DB access).
2. **Multi-Dimensional Risk Vector (Not One Black-Box Score)**:
   - Assess all **8 due-diligence areas**, then score the **6 risk dimensions separately** (`code_dependencies`, `architecture_coupling`, `data_integrity`, `operations_slo`, `security_supply_chain`, `business_criticality`) with configurable weights and explicit **`evidence_confidence`** (`HIGH`/`MEDIUM`/`LOW`).
   - **Critical Rule**: Absence of automated tests does **NOT** automatically mandate a `FULL_REWRITE`. A stable core system carrying complex undocumented business rules and high downtime cost is frequently safer to preserve via **Characterization Tests + Strangler Fig / Branch by Abstraction**.
3. **Business-Rule Archaeology**:
   - Before proposing migration cuts, cross-reference database triggers/constraints/stored procedures, API validators, batch cron jobs, and historical incident workarounds to surface hidden domain invariants.
4. **Migration Economics (Refactor vs Rewrite TCO)**:
   - Model `build_transition_cost + dual_run_coexistence_cost + data_reconciliation_cost + risk_adjusted_delay_cost` across 3–5 years for `STRANGLER_FIG_REFACTOR`, `PHASED_MODULARIZATION`, `ENCAPSULATE_RETAIN`, and `FULL_REWRITE`.

---

## 2. Deterministic Forensics & Economics Engine

Paths in these commands start at the skills folder. From a project, put that folder in front, for example `python "<skills>/shadow-modernize/scripts/..."`, and keep data paths relative to the project.

```powershell
python "shadow-modernize/scripts/modernize_forensics_engine.py" --self-test
python "shadow-modernize/scripts/modernize_forensics_engine.py" --scan-repo path/to/legacy_repo
python "shadow-modernize/scripts/modernize_forensics_engine.py" --evaluate-options path/to/system_profile.json
```

- **Reuse & Preservation Gate (`OFFICIAL-FIRST-DEPENDENCY-POLICY.md`):** Preserve established framework routing, auth/SSO SDKs (`file:../sdk/sso-client`), and package patterns unless verified insecure/obsolete or explicitly approved for replacement by the Monarch (`official_first_verifier.py`).

## Reference Guide

Load every module the task touches; there is no numeric limit. Skip modules unrelated to the task.

| Task / Scenario | Load Reference |
| :--- | :--- |
| `L0_READ_ONLY` Static Forensics, 6-Axis Multi-Dimensional Risk Vectors, `evidence_confidence` & SDK Preservation | [references/01-readonly-forensics-and-multidimensional-risk-vectors.md](references/01-readonly-forensics-and-multidimensional-risk-vectors.md) |
| 5-Strata Business-Rule Archaeology (Triggers, Cron, Views), External DB Coupling & Characterization Parity | [references/02-business-rule-archaeology-and-characterization-seams.md](references/02-business-rule-archaeology-and-characterization-seams.md) |
| Strangler Fig vs Rewrite 3–5 Yr Coexistence TCO, Shadow-Compare Parity & Mandatory Slice Retirement | [references/03-strangler-vs-rewrite-coexistence-tco-and-cutover-parity.md](references/03-strangler-vs-rewrite-coexistence-tco-and-cutover-parity.md) |
| Deep Methodology & Cutover Templates | [methodologies/TECHNICAL-FORENSICS-AND-MIGRATION-ECONOMICS.md](methodologies/TECHNICAL-FORENSICS-AND-MIGRATION-ECONOMICS.md) & [playbooks/DUE-DILIGENCE-AND-CUTOVER-TEMPLATES.md](playbooks/DUE-DILIGENCE-AND-CUTOVER-TEMPLATES.md) |
| Deterministic Forensics & Economics Engine & Specialist Eval Suite | [scripts/modernize_forensics_engine.py](scripts/modernize_forensics_engine.py) & [evaluations.md](evaluations.md) |

## Decision checks

- MUST require traceable evidence for every weighted risk dimension used to rank strategies.
- MUST keep missing evidence distinct from a low measured risk score.
- MUST validate score ranges, weight semantics and allowed confidence levels explicitly.
- MUST expose every default economic coefficient and label uncalibrated values as assumptions.
- MUST NOT present a heuristic risk penalty as an observed project cost.
- SHOULD report ranking sensitivity and decision-changing uncertainties before recommending migration commitment.
- MUST preserve archaeology and characterization gates before extracting undocumented business rules.
