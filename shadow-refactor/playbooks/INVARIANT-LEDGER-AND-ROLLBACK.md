# Invariant Ledger, Verification & Rollback Playbook

```yaml
record_id: "REF-0001"
precedents_inspected: ["src/billing/invoice.service.ts:12-88"]
invariants_locked:
  - "HTTP 422 envelope shape `{ code, field, message }` unchanged"
  - "Rounding mode HALF_EVEN preserved on IDR/USD invoice totals"
  - "Existing role guard `requireOrgMember` remains on controller boundary"
characterization_suite:
  before_refactor_exit_code: 0
  after_refactor_exit_code: 0
  cases_count: 14
  before_suite: "<before-suite-digest>"
  after_suite: "<after-suite-digest>"
  before_fixture: "<before-fixture-digest>"
  after_fixture: "<after-fixture-digest>"
  before_oracle: "<before-oracle-digest>"
  after_oracle: "<after-oracle-digest>"
  before_snapshot: "<before-snapshot-digest>"
  after_snapshot: "<after-snapshot-digest>"
changed_files: ["src/billing/tax-calculator.ts", "tests/billing/tax.char.spec.ts"]
allowed_scope_files: ["src/billing/tax-calculator.ts", "tests/billing/tax.char.spec.ts"]
silent_contract_changes: []
adr_approved_for_new_pattern: true
baseline_hash: "<captured-dirty-baseline-digest>"
rollback_base_hash: "<inverse-patch-base-digest>"
rollback: "After approval, reverse owned hunks only if the baseline and current post-edit hashes match."
```

Replace all placeholders with independently measured values. The paired digests must match for behavior-preserving changes.
