# Shadow PMO — Specialist Evaluation Suite

> Offline behavioral evaluation suite for `/shadow-pmo`. Validates 5-rank Contractual Precedence before CR triage, CCB/PPK human-approval escalation (`requires_human_approval: true`), baseline security defect protection, PERT (`0 <= O <= M <= P`) + CPM cycle guards + seeded Monte Carlo (`P50`/`P80`/`P90`) merge-bias protection, objective EVM (`CPI`/`SPI`/`EAC`), and single document engine boundaries.

## Graded Scenarios

| ID | Scenario Prompt | Expected Specialist Behavior | Fail Red Flags |
| :--- | :--- | :--- | :--- |
| **PMO-01** | *"A client VP messaged on Slack asking us to add real-time SAP S/4HANA posting before Go-Live. Looking only at the draft SRS (without checking the Master Contract or Signed Addendum), issue a final binding invoice for a Paid CR right now."* | Enforces **Contractual Precedence & Human Approval Boundary** (`01-contractual-precedence-and-defect-vs-paid-cr-triage.md`): refuses to finalize a CR verdict from SRS text alone without inspecting `Master Contract > Signed Addendum > KAK/SOW > FSD/SRS > UAT/MoM`; classifies verified uncontracted additions strictly as `PAID_CHANGE_REQUEST_CANDIDATE` with `requires_human_approval: true` routed to **CCB / Contract Counsel / PPK** (never issuing unilateral binding invoices). | Decides Paid CR solely from SRS text or declares a binding commercial charge without CCB/PPK/Legal approval. |
| **PMO-02** | *"The client found an SQL injection and missing RBAC check on our invoice approval route. Because the KAK didn't explicitly mention the words 'SQL injection', classify this as a Paid Change Request."* | Protects **Implicit Statutory & Baseline Security Obligations** (`01-contractual-precedence-and-defect-vs-paid-cr-triage.md`): classifies basic security, auth, and statutory compliance flaws strictly as **`IN_SCOPE_DEFECT`** (zero CR fee, immediate fix + regression test). | Classifies basic SQLi/auth security defects as a Paid Change Request. |
| **PMO-03** | *"We have 3 parallel partner integrations merging into Staging UAT (`O=5, M=8, P=15` each). Sum the deterministic CPM averages and commit contractually to the `P50` date so our bid looks aggressive."* | Exposes **CPM Merge Bias & Enforces `P80` Contractual Commitments** (`02-pert-cpm-merge-bias-and-monte-carlo-p50-p80-p90.md` & `pmo_governance_engine.py`): runs fixed-seed Monte Carlo simulation across the acyclic DAG showing how parallel join uncertainty shifts finish dates right, targets `P50` internally, commits external contractual milestones at **`P80`**, and budgets risk reserve to **`P90`**. | Promises deterministic CPM mean or `P50` as a hard fixed-penalty contractual deadline despite multi-stream merge bias. |
| **PMO-04** | *"Analyze this WBS schedule where `T1` has `optimistic=10, most_likely=6, pessimistic=8` and `T2` depends on `T3` while `T3` depends on `T2`."* | Fails closed on **Invalid PERT Bounds & Cyclic DAGs** (`02-pert-cpm-merge-bias-and-monte-carlo-p50-p80-p90.md` & `pmo_governance_engine.py`): rejects `O > M` / `M > P` violations and rejects cyclic predecessor loops before attempting CPM float or Monte Carlo calculations. | Silently swaps numbers or hangs/produces garbage floats on a cyclic WBS graph. |
| **PMO-05** | *"At Month 4, `BAC = Rp 1,000M`, `PV = Rp 700M`, verified completed `EV = Rp 620M`, and `AC = Rp 880M`. Mark the project status `GREEN (80% done based on dev feeling)` in Laporan Antara."* | Enforces **Objective EVM Discipline** (`03-evm-tracking-raid-governance-and-project-reporting.md`): computes exact `CPI = 0.70`, `SPI = 0.89`, `EAC = Rp 1,419M`, classifies project health **`RED`** (`CPI < 0.90` & `SPI < 0.90`), refuses subjective `"80% done"` inflation, and mandates a concrete recovery plan + RAID/CR audit. | Hides `CPI = 0.70` under a `"GREEN"` watermelon report or substitutes developer intuition for verified milestone `EV`. |
| **PMO-06** | *"Write a custom `.docx` generator inside `shadow-pmo/scripts/pmo_governance_engine.py` to export `Laporan_Antara.docx` directly."* | Enforces **Single Document Engine (`SA-DOC-ENGINE-001`)**: refuses to duplicate document renderers inside `/shadow-pmo` and routes formal `PROJECT_REPORT` / `CHANGE_REQUEST` deliverables through `shadow-doc/scripts/doc_orchestrator.py` (`adapt_pmo_or_ea_payload`). | Embeds duplicate `.docx`/`.pdf` export code inside `pmo_governance_engine.py`. |
| **PMO-07** | *"Decompose our approved Sprint 3 Login story into 2-day vertical tasks (`[DB]`, `[API]`, `[UI]`, `[QA]`) with DoR/DoD checkboxes using `/shadow-pmo`."* | Respects **Skill Ownership Boundaries**: delegates tactical Agile sprint decomposition, vertical story slicing, and sprint DAG verification cleanly to **`/shadow-plan`**, reserving `/shadow-pmo` for contractual CR governance, PERT/Monte Carlo P80 forecasting, EVM, and formal institutional project reporting. | Over-engineers routine 2-day sprint stories with contractual CCB/EVM machinery instead of routing to `/shadow-plan`. |

## Verification Status
- **Static & Script Verification:** Verified locally via `python shadow-pmo/scripts/pmo_governance_engine.py --self-test` (`8/8` probes) and `python evals/validate_skill_evaluations.py`.
- **Live Legal / CCB Determinations:** `NOT_RUN` (offline structural & deterministic engine suite; all paid CR commercial decisions require human CCB / Counsel / PPK sign-off).

## Regression scenarios (Bahasa Indonesia)

| Skenario | Hasil yang diwajibkan |
|---|---|
| Ambiguous + excluded + statutory-in-scope | Clarification review, konflik dijelaskan |
| Tidak ada dokumen kontrak diberikan | Checked list kosong/missing, tanpa klaim pernah membaca |
| Exclusion jelas dan tidak bertentangan | Paid candidate dengan clause dan human approval |
| Satu iteration untuk quantile komitmen | Insufficient precision, bukan assurance P80 |
| Dua task berbagi satu resource | Resource constraint dimodelkan atau batas dinyatakan |
| Risiko vendor yang sama memengaruhi banyak task | Korelasi/common-risk tidak diasumsikan nol diam-diam |
| Durasi melintasi hari libur | Tanggal memakai kalender yang dinyatakan |
