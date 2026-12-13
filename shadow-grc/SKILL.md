---
name: shadow-grc
description: "Use when auditing COBIT capability, ISO 27001 SoA, SPBE or banking IT controls. Not for hands-on AppSec (/shadow-sec)."
---

# `/shadow-grc` — Evidence-Based Governance & Regulatory Assurance

Use this skill whenever the **Monarch** invokes `/shadow-grc`, executes IT governance/security readiness assessments, designs risk registers, builds a Statement of Applicability (`SoA`), or prepares audit workpapers for Banking, Government SPBE, BUMN, or Enterprise engagements.

Integrates with [`shadow-monarch/reference/CONSULTING-INTELLIGENCE-CORE.md`](../shadow-monarch/reference/CONSULTING-INTELLIGENCE-CORE.md) and deep methodologies:
- [`methodologies/AUDIT-LIFECYCLE-AND-REGULATORY-CROSSWALK.md`](methodologies/AUDIT-LIFECYCLE-AND-REGULATORY-CROSSWALK.md) — Risk-based audit lifecycle, Design vs Operating control testing, COBIT 2019 capability vs maturity rules, ISO/IEC 27001:2022 Clauses 4–10 + 93 Annex A controls, SPBE/Indeks KAMI, and **POJK 11/POJK.03/2022 + PADK OJK Nomor 1 Tahun 2026**.
- [`playbooks/WORKPAPERS-AND-ASSURANCE-TEMPLATES.md`](playbooks/WORKPAPERS-AND-ASSURANCE-TEMPLATES.md) — Audit Workpaper, Regulatory Obligations Register, Control Test Sheet, SoA Matrix, Evidence Sufficiency Matrix, Management Action Plan, and Executive Assurance Report.

---

## 1. Execution Contract (Evidence & Regulatory Precision)

1. **Context & Regulatory Applicability First**: Query `consulting_core.py --check-regulations` for the client's sector.
   - For Indonesian Banking after **1 March 2026**, apply **POJK 11/POJK.03/2022** + **PADK OJK No. 1 Tahun 2026** (never cite revoked `SEOJK 21/SEOJK.03/2017` as active).
   - For SPBE/Government, verify exact **Indeks KAMI BSSN** workbook version before scoring.
2. **Full Audit Lifecycle & Control Testing**:
   - Follow `Scoping -> Audit Universe -> Risk-Based Plan -> Evidence Request (PBC) -> Sampling Rationale -> Fieldwork -> 6-Part Finding -> Management Response -> Remediation & Follow-Up`.
   - Test **Design Effectiveness** (does the policy/control address the risk?) separately from **Operating Effectiveness** (evidence of consistent execution across sampled periods).
3. **Methodological Precision**:
   - **COBIT 2019**: Evaluate **Process Capability (0–5 per objective)** separately from **Focus Area Maturity (0–5 systemic aggregate)** — never collapse both into one unverified number.
   - **ISO/IEC 27001:2022**: Cover **Management System Clauses 4–10** alongside the **93 Annex A Controls** (`37` Organizational, `8` People, `14` Physical, `34` Technological) with explicit SoA justification for inclusions/exclusions.
   - Respect copyright boundaries: map and reference standards legitimately without reproducing proprietary full text.
4. **6-Part Defensible Findings & Escalation Boundary**:
   - Every finding MUST carry: `Criteria`, `Condition`, `Cause`, `Effect/Risk`, `Recommendation`, and `Evidence Ref` + confidence level.
   - Never declare an organization officially "ISO 27001 Certified" or "Regulator Approved" based on internal/advisory self-assessment.

---

Record assessment jurisdiction, date, control owner and evidence period. A policy can support design review. Operating effectiveness also needs a defined population, sample, workpaper and reviewer for that period. Mark missing evidence pending.

## 2. Deterministic Assurance Engine

Paths in these commands start at the skills folder. From a project, put that folder in front, for example `python "<skills>/shadow-grc/scripts/..."`, and keep data paths relative to the project.

```powershell
python "shadow-grc/scripts/grc_assurance_engine.py" --self-test
python "shadow-grc/scripts/grc_assurance_engine.py" --assess-cobit path/to/cobit_scores.json
python "shadow-grc/scripts/grc_assurance_engine.py" --validate-soa path/to/iso27001_soa.json
python "shadow-grc/scripts/grc_assurance_engine.py" --validate-findings path/to/findings.json --sector BANKING --as-of-date YYYY-MM-DD
```

## 3. Document Rendering Boundary (`SA-DOC-ENGINE-001`)

- `/shadow-grc` owns COBIT/ISO 27001/POJK/SPBE assurance logic and 6-part findings; NEVER duplicate `.docx`/`.pdf`/`.html` rendering inside `grc_assurance_engine.py`.
- Route formal `GRC_ASSESSMENT` deliverables through `shadow-doc/scripts/doc_orchestrator.py` (existing repo generator first, or Global Engine via `domain_adapters.py::adapt_grc_payload` preserving all finding evidence refs).

## Reference Guide

Load every module the task touches; there is no numeric limit. Skip modules unrelated to the task.

| Task / Scenario | Load Reference |
| :--- | :--- |
| COBIT 2019 Capability vs Maturity, ISO/IEC 27001:2022 Clauses 4–10 + 93-Control SoA & Non-Certification Boundaries | [references/01-cobit-2019-capability-maturity-and-iso27001-soa.md](references/01-cobit-2019-capability-maturity-and-iso27001-soa.md) |
| Dated Indonesian Regulatory Assurance (`POJK 11/2022` + `PADK OJK 1/2026` revoking `SEOJK 21/2017`, SPBE & Indeks KAMI BSSN) | [references/02-indonesian-regulatory-assurance-pojk-padk-and-spbe-kami.md](references/02-indonesian-regulatory-assurance-pojk-padk-and-spbe-kami.md) |
| Risk-Based Audit Fieldwork, Design vs Operating Effectiveness (`DE`/`OE`) Sampling & 6-Part Defensible Findings | [references/03-audit-fieldwork-de-oe-sampling-and-6part-findings.md](references/03-audit-fieldwork-de-oe-sampling-and-6part-findings.md) |
| Deep Methodology & Workpaper Templates | [methodologies/AUDIT-LIFECYCLE-AND-REGULATORY-CROSSWALK.md](methodologies/AUDIT-LIFECYCLE-AND-REGULATORY-CROSSWALK.md) & [playbooks/WORKPAPERS-AND-ASSURANCE-TEMPLATES.md](playbooks/WORKPAPERS-AND-ASSURANCE-TEMPLATES.md) |
| Deterministic GRC Assurance Engine & Specialist Eval Suite | [scripts/grc_assurance_engine.py](scripts/grc_assurance_engine.py) & [evaluations.md](evaluations.md) |

## Decision checks

- MUST validate every required objective and control identifier against a versioned scope.
- MUST reject duplicate control IDs and mismatched taxonomy assignments.
- MUST NOT count duplicate references as independent evidence or infer confidence from reference count alone.
- MUST distinguish a partial assessment from complete scope coverage.
- MUST keep assurance readiness unresolved when a required objective or required evidence is missing.
- MUST separate an internal summary heuristic from the assessment method defined by the adopted framework.
- MUST preserve human assurance/signoff authority and never equate schema PASS with certification.
