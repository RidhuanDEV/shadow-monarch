# Client identity and mutation outcomes

Use for authenticated data, identity changes or critical writes. Static presentation
needs none of this state. Server authorization applies on every request.

## Reads

Key the cache by a non-secret subject identifier, tenant, permission revision,
resource and normalized query parameters. Create a fresh epoch at each login,
logout, permission or tenant change, including A to B to A. Keep server-rendered
user caches per request. Never key by a bearer token.

Invalidate the epoch before aborting pending requests. Clear sensitive views,
subscriptions and old cache partitions. Default to memory only. Where persistence
is necessary, clear persisted queries and history snapshots at logout, notify
other tabs and block hydration or back navigation until current scope is verified.
Check the captured epoch and request identity again before publishing either
data or errors. Cancellation alone can race a completed response.

```ts
export function canPublish(captured: symbol, current: symbol, signal: AbortSignal): boolean {
  return captured === current && !signal.aborted
}
```

Use a fresh Symbol for each epoch and abort the previous read when superseded.
Never persist or reconstruct this process-local token.

## Writes

For a simple editor, serialize per entity and retain the draft while pending.
For concurrent edits keep a confirmed version and patches indexed by operation ID.
Submit preconditions only when supported by the API. Apply a confirmation only
to the matching scope and a non-stale revision. On confirmed rejection remove
only that operation's patch. Rebase from authoritative state after conflicts or
refetch once outstanding writes settle. If B succeeds before A fails, keep B.

After timeout, disconnect or client cancellation, mark the operation
`outcome_unknown`. Preserve the draft privately within its original scope.
Reconcile via the documented status lookup or repeat with the same operation
key only under a verified idempotency contract. If neither exists, block resubmit,
show the uncertainty and escalate the missing recovery contract to the API owner.
