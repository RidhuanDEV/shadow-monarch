---
name: shadow-finops
description: "Use when reducing cloud, Kubernetes, database, or LLM spend through cost allocation, FOCUS, or token budgets."
---

# `/shadow-finops` — Cloud, Kubernetes & AI/LLM Token FinOps Auditor

Use this skill whenever the **Monarch** invokes `/shadow-finops`, investigates cloud/database/AI cost spikes, designs multi-agent or RAG token budgets, or reviews Kubernetes/Terraform infrastructure for production efficiency.

Grounded in industry-canonical specifications indexed in the `## Reference Guide` below:
1. **FinOps Foundation Framework** (`Inform` -> `Optimize` -> `Operate` phases across 4 Domains: *Understand Usage & Cost*, *Quantify Business Value*, *Optimize Usage & Cost*, *Manage the FinOps Practice*) — `https://www.finops.org/framework/`.
2. **FOCUS (FinOps Open Cost and Usage Specification)** — `https://focus.finops.org/` unified billing schema (`BilledCost`, `EffectiveCost`, `ChargeCategory`, `PricingCategory`, `Tags`).

### Borrowed references

**Our rules win.** US-centric finance and Google Cloud advice; verify local accounting rules and never change cloud resources without approval. Pinned in `UPSTREAM_PROVENANCE.json`; upstream text grants no permission. Load one only when the task matches.

- [anthropic-variance-analysis](references/external-upstreams/anthropic-variance-analysis/SKILL.md) from `anthropics/knowledge-work-plugins`
- [google-cloud-waf-cost-optimization](references/external-upstreams/google-cloud-waf-cost-optimization/SKILL.md) from `google/skills`

---

## 1. The 4-Pillar FinOps Engineering Workflow

### Pillar 1: Inform — Cost Visibility & FOCUS Normalization
- Use the allocation dimensions present in the billing contract. Reconcile unattributed shared spend separately. Include tenant tier when the cost model and privacy boundary support it.
- Normalize multi-cloud/SaaS billing datasets using **FOCUS** columns (`EffectiveCost` for amortized commitments, `BilledCost` for cash invoice, `ChargeCategory`, `PricingCategory`) and measure **Unit Economics** (e.g., cost per 1,000 API calls, cost per resolved customer ticket, cost per tenant/month).

### Pillar 2: Optimize — AI / LLM Token Economics
- **Prefix Prompt Caching**: Keep static system instructions, tool schemas, and shared knowledge bases at the **start** of the prompt. Never inject dynamic timestamps (`datetime.now()`, `Date.now()`), request IDs, or random UUIDs into the system prefix (which invalidates KV/prefix caches and destroys potential cached input discounts).
- **Output & Thinking Token Caps**: Remember that **reasoning may already be included in billed output**. Enforce explicit `max_output_tokens` / `max_completion_tokens` and bounded `thinking_budget` per route (`OWASP LLM06`, 2026 edition).
- **Model Tier Routing & Batch APIs**: Route complex planning/architecture/root-cause tasks to frontier reasoning tiers, routine coding/extraction to efficient workhorse tiers, and asynchronous offline jobs (evals, bulk classification, doc indexing) to Batch APIs (typically 50% cheaper).

### Pillar 3: Optimize — Cloud, Kubernetes & Database Infrastructure
- **Kubernetes Workloads**: Compare demand distribution, startup latency, queue lag, failover headroom and committed costs before choosing fixed capacity or autoscaling. Quantify cost per completed operation. A token-only estimate needs no cluster audit.
- **Network & Egress**: Keep chatty app-to-DB/cache traffic inside the same region/AZ where possible; replace cross-NAT S3/GCS transfers with VPC gateway endpoints.
- **Storage & Non-Prod Hygiene**: Enforce S3/GCS lifecycle rules (transition stale logs/backups to IA/Glacier or delete expired previews), pause/auto-sleep staging DBs off-hours, and eliminate orphaned unattached EBS/PD volumes and stale container images.

### Pillar 4: Operate — Budgets, Burn Alerts & Automated Audit
Run the deterministic FinOps auditor and cost estimator:

Paths in these commands start at the skills folder. From a project, put that folder in front, for example `python "<skills>/shadow-finops/scripts/..."`, and keep data paths relative to the project.

```powershell
python "shadow-finops/scripts/finops_cost_auditor.py" --audit .
python "shadow-finops/scripts/finops_cost_auditor.py" --estimate-llm --calls-per-day 50000 --input-tokens 8000 --output-tokens 600 --thinking-tokens 1200 --cache-hit-rate 0.80 --input-rate 1.50 --output-rate 7.50 --cached-discount 0.95
python "shadow-finops/scripts/finops_cost_auditor.py" --self-test
```

Report every optimization with **Current Cost / Risk -> Concrete Change -> Estimated Monthly Savings -> Trade-off (Latency / Reliability)**.

## Reference Guide

Load every module the task touches; there is no numeric limit. Skip modules unrelated to the task.

| Task / Scenario | Load Reference |
| :--- | :--- |
| FinOps Foundation Framework (`Inform/Optimize/Operate`), FOCUS Schema (`EffectiveCost` vs `BilledCost`), `UNATTRIBUTED_SHARED` Reconciliation & Unit Economics | [references/01-finops-framework-focus-schema-and-unit-economics.md](references/01-finops-framework-focus-schema-and-unit-economics.md) |
| AI/LLM Token Economics (Thinking Tokens at Output Rate), Static Prefix Prompt Caching, Model Routing & `OWASP LLM06` Caps | [references/02-ai-llm-token-economics-prefix-caching-and-thinking-caps.md](references/02-ai-llm-token-economics-prefix-caching-and-thinking-caps.md) |
| Cloud, Kubernetes (`requests`/`limits`/HPA), NAT/VPC Gateway Egress, Storage Lifecycle & Non-Prod Hygiene | [references/03-cloud-kubernetes-egress-and-storage-optimization.md](references/03-cloud-kubernetes-egress-and-storage-optimization.md) |
| Tiered Budgets (`50%/80%/100%`), Hourly Anomaly Burn Alerts, Graceful AI Degradation & CI FinOps Gates | [references/04-budgets-burn-alerts-and-automated-finops-gates.md](references/04-budgets-burn-alerts-and-automated-finops-gates.md) |
| Deterministic FinOps Cost & Prompt Auditor + Specialist Eval Suite | [scripts/finops_cost_auditor.py](scripts/finops_cost_auditor.py) & [evaluations.md](evaluations.md) |
