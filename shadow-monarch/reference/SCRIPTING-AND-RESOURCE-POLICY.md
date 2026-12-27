# Scripting and local resource use

Apply [global rules 10 and 27](../GLOBAL.md) when choosing a script language, scheduling heavy local automation or diagnosing CPU and memory use. This guide grants no execution permissions.

## Choose the runtime

Follow the user's constraints and project conventions. Check nearby scripts, manifests, lockfiles and CI. Reuse an existing command when it does the job. Keep the repo's test runner, package manager and supported runtime versions.

Use these defaults only when the project leaves the choice open and the tools are available.

| Work | Starting choice | What to check |
| --- | --- | --- |
| Temporary automation, routing, validation, JSON, CSV, YAML, AI or data processing | Python | Reuse installed libraries. Check for an existing YAML parser. |
| Browser and web automation | TypeScript | Reuse the project's browser fixtures and runner. Keep Python if the suite already uses it. |
| API tests | Service's test stack | Preserve existing clients, fixtures and assertions. |
| Windows process and file automation | PowerShell | Check the installed edition and path handling. |
| Long-lived CLI or worker manager | Go | Prefer it when packaging or concurrency justifies a compiled tool. |
| Measured CPU-intensive computation | Go or Rust | Compare the hot operation on equivalent input and verify output parity. |

Keep the existing language when it meets the need. A missing runtime or package calls for an available alternative or the usual dependency approval. Avoid introducing a second lockfile.

## Schedule local work

1. Count jobs likely to sustain CPU or memory pressure, such as renders, browser test workers and parallel builds. Lightweight reads and idle wrappers consume no heavy-job slots.
2. Start with **at most two heavy jobs** across the local task, including its subagents. Give each worker a share of one budget. Count the executing children of a launcher once. A test runner with two active browser workers fills both slots. Queue other heavy work before launch.
3. Use the runner's own concurrency setting or a bounded queue. If nested fan-out is unknown, run one job first and inspect its children. Respect lower project limits. Reduce concurrency when the machine is under pressure. A higher limit needs explicit user direction or a documented project requirement for this environment. A CI setting alone does not establish local capacity.
4. Avoid duplicate launches. Prefer completion events or bounded polling with backoff. Apply wall and idle timeouts with [bounded_exec.py](../scripts/bounded_exec.py) to blocking commands. Track exact ownership, release slots after workers exit and clean up in `finally` on success, failure, timeout or cancellation. If ownership or exit is uncertain, pause dispatch and report it. Leave unrelated processes and active MCP sessions alone.

For six independent FigCraft renders, start two and queue four. When one finishes, start one more. If each launcher itself starts two render workers, run one launcher at a time. This is an agent scheduling rule. It cannot throttle unrelated sessions or change jobs already running.

## Verify before changing languages

Sample CPU and memory for the launcher and child processes over the same interval. Record worker count, input size and elapsed time. If the renderer accounts for most of the load, try fewer render workers first. If the script itself dominates, profile the hot operation before proposing a rewrite.

Within the [approved scope](EXECUTION-APPROVAL-PROTOCOL.md), compare the same input at one and two workers. Check outputs, peak resource use, elapsed time and cleanup. Report unmeasured results. A lower peak can cost more wall time. Load tests, stress tests and paid evaluations still require separate approval.
