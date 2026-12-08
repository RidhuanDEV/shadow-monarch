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
2. Require `Idempotency-Key`. Scope it to tenant and endpoint and store a hash of the request.
3. **One transaction:**
   - Insert the key under a unique constraint. On conflict: same hash returns the stored response, different hash is `422`, still running is `409`.
   - Reserve stock with a guarded update (`... SET qty = qty - :n WHERE id = :id AND qty >= :n`); zero rows means `409`.
   - Insert the order, the outbox row and the audit row.
   - Store the response with the key.
4. Commit. Call external providers **outside** the transaction.
5. A worker reads the outbox, publishes, and marks it sent. Consumers dedupe by event id.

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
| Database error mid-transaction | No order, no stock change, key reusable |

Report which rows were executed; an unexecuted row is `NOT_RUN`.

## Related owners

`shadow-concurrency` (outbox, queues), `shadow-db` (isolation, locks), `shadow-auth` and `shadow-sec` (ownership, abuse), `shadow-observe` (alerts on stuck pending orders).
