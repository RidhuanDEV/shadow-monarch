# Debug Report, Reproduction & Shared Evidence Envelope Template

## `debug-report.md` Structure
```yaml
record_id: "DBG-0001"
task_id: "TASK-001"
repo_ref: "<git-sha>"
symptom: "POST /webhooks/payment returns 500 on concurrent retries"
expected_behavior: "Duplicate webhook returns 200 idempotently without throwing"
observed_behavior: "Unhandled unique constraint violation causes 500"
root_cause: "The read and insert raced on the event key"
hypotheses_tested:
  - id: H1
    status: REFUTED
    claim: "DB pool exhausted under burst"
    disconfirming_observation: "Pool active connections stayed at 2/20 during 500s -> REFUTED"
  - id: H2
    status: CONFIRMED
    disconfirming_observation: "A single committed insert with no duplicate-key error would refute this mechanism."
    claim: "Concurrent requests race past select-then-insert check without ON CONFLICT"
    probe_result: "Two parallel requests trigger SQLSTATE 23505 -> CONFIRMED"
evidence:
  - phase: before_fix
    outcome: ASSERTION_FAILED
    test_id: "test_event_key_conflict"
    fixture: "same-event-two-connections"
    command: "pytest tests/test_webhook_race.py"
    exit_code: 1
    observed_at: "2026-11-16T12:00:00+07:00"
  - phase: after_fix
    outcome: PASSED
    test_id: "test_event_key_conflict"
    fixture: "same-event-two-connections"
    command: "pytest tests/test_webhook_race.py"
    exit_code: 0
    observed_at: "2026-11-16T12:05:00+07:00"
change:
  files: ["src/webhooks/handler.py", "tests/test_webhook_race.py"]
  risk: "low"
verification:
  status: "PASS"
  limitations: ["Tested against local SQLite/Postgres fixture; production spike load not simulated"]
rollback: "git revert <commit>"
```

**Escalation & Rollback:** Always redact `Authorization`, API keys, DSN passwords, and PII before saving debug artifacts.
