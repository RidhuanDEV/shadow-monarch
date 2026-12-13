# Critical mutation, end to end (order with payment or stock)

One worked path from request to proof. Adapt names to the repository; keep the order of the guarantees.

## Invariants (write them first)

1. One client intent creates at most one order, even with retries and double clicks.
2. Stock never goes below zero.
3. Money is stored in integer minor units with a currency.
4. A message is published only for a committed order, and may be delivered more than once.
5. Every state change is attributable.

## Request path

1. Authenticate, authorize the resource and tenant, validate the body. Compute prices on the server.
2. Require `Idempotency-Key`. Scope it to tenant, authenticated principal and operation and store a hash of the request.
3. **One transaction:**
   - Insert the key under a unique constraint. On conflict: same hash returns the stored response, different hash is `422`, still running is `409`.
   - Reserve stock with a guarded update (`... SET qty = qty - :n WHERE tenant_id = :tenant AND id = :id AND qty >= :n`); zero rows means `409`.
   - Insert the order, the outbox row and the audit row.
   - Store the response with the key.
4. Commit. Call external providers **outside** the transaction.
5. A worker reads the outbox, publishes, and marks it sent. Consumers dedupe by event id.

## Executable adapter and database boundaries

Run `python -m unittest discover -s shadow-api/tests -p test_order_unit_of_work.py -v` for the [SQLite example](../scripts/order_unit_of_work.py). The authenticated caller passes one idle, dedicated connection. BEGIN IMMEDIATE serializes writers. The same handle checks permissions, reserves the scoped key, decrements stock, writes order, audit and outbox, and persists the response. A repository may neither acquire its own pool handle nor commit the caller's work. The second connection models contention without a broker. In production discard a disconnected connection and reconcile on a fresh primary connection.

For PostgreSQL READ COMMITTED, use a bounded lock timeout and INSERT ... ON CONFLICT DO NOTHING RETURNING on the ledger key. If no row returns, read the winner in a fresh statement and compare the digest. If still absent, reconcile or defer. A timed-out lock can yield bounded 409 after rollback. Roll back a transaction-aborting 23505 before any further queries, or revert to an enclosing savepoint. A separate long reservation requires a committed lease, fencing token and recovery worker.

A single guarded stock row needs a quantity constraint. For transfers lock both authorized tenant accounts by stable ID order, recheck funds and currency, post both entries with a balance constraint and audit together. For a predicate spanning a changing set of rows use a shared quota guard or SERIALIZABLE. Atomic writes alone allow write skew. On 40001 or 40P01 after known abort restart the whole transaction including reads with bounded jitter, a shared attempt budget and total deadline. No automatic retries for invalid data, access denial or provider effects.

## External payment

Send your own idempotency reference to the provider. A timeout means *unknown*, not failed: keep the order pending and reconcile by query or webhook. Verify webhook signatures and ignore repeats. See `/shadow-integrate`.

## Failure tests (the proof)

| Inject | Expect |
| :--- | :--- |
| Same request twice in parallel | One order, identical responses or one `409` |
| Two buyers for the last item | One success, one `409`, quantity zero |
| Crash after commit, before publish | The outbox row is published after restart |
| Message delivered twice | One effect |
| Provider timeout | Pending state, later reconciled; no second charge |
| Confirmed abort before commit | No writes survive, retry only with the same key |
| Lost commit acknowledgement | COMMIT_OUTCOME_UNKNOWN, reconcile original scope and digest on primary before any new execution |

Report which rows were executed; an unexecuted row is `NOT_RUN`.

## Related owners

`shadow-concurrency` (outbox, queues), `shadow-db` (isolation, locks), `shadow-auth` and `shadow-sec` (ownership, abuse), `shadow-observe` (alerts on stuck pending orders).
