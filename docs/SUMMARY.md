# Emergency Assistance Funding: Summary

A headless MCP server over stdio for Community Bridge staff to request, decide, pay and report on emergency assistance. Full detail is in [SPEC.md](SPEC.md).

## 1. The problem

Requests and payments are tracked in spreadsheets. Staff need to know how much of each grant fund is committed, paid and available, from AI assistants and other MCP clients, without overspending, paying twice or seeing another nonprofit's records.

**Users and workflow.** A case worker submits a request, a program manager approves or rejects it, and finance records a simulated payment. All three can read records and funding summaries.

**Out of scope.** UI, real payments, OAuth, hosting, AI agent, MCP resources and prompts, participant intake, partial payments, cancellations, refunds, editing requests.

## 2. Business rules

**States:** `pending → approved → paid`, or `pending → rejected`. Nothing else is allowed.

**Money:** per fund, `available = allocation − committed − paid`.

| Step ($10,000 fund, $300 request) | Committed | Paid | Available |
|---|---|---|---|
| Submit | 0 | 0 | 10,000 |
| Approve | 300 | 0 | 9,700 |
| Pay | 0 | 300 | 9,700 |

- Submitting reserves nothing. Approval needs `amount <= available`, else `INSUFFICIENT_FUNDS`.
- Amounts are positive decimal strings such as `"300.00"`, stored as integer cents.
- Balances are calculated from request rows, never stored.

**Retries.** `create_request` takes an `idempotency_key`: same key and content returns the original, same key with different content is `IDEMPOTENCY_CONFLICT`. Repeating an approval, rejection or payment returns `replayed: true` and changes nothing.

**Concurrency.** Each command runs in one `BEGIN IMMEDIATE` transaction, so only one writer can check and update funds at a time.

## 3. Design

```
MCP client -> server/ (MCP adapter) -> domain/ (rules) -> storage/ (SQLite)
```

**Data.** `organizations` own `staff`, `participants`, `funds` and `requests`; each request has at most one `payment`. Composite foreign keys stop links across nonprofits, and unique constraints stop duplicate payments and submissions.

**Why SQLite.** Local persistence with no server to run, and real transactions. Production would use PostgreSQL with row locks.

## 4. Tools

| Tool | Who | Effect |
|---|---|---|
| `list_participants`, `list_funds` | All | Read |
| `create_request` | Case worker | Adds a pending request |
| `approve_request` | Program manager | Reserves funds |
| `reject_request` | Program manager | Marks rejected |
| `record_payment` | Finance | Moves committed to paid |
| `get_request`, `list_requests`, `get_funding_summary` | All | Read |

Every tool has input and output schemas and rejects unknown arguments. Errors set `isError` and return a code and a plain-language message as text: `INVALID_INPUT`, `UNAUTHENTICATED`, `FORBIDDEN`, `NOT_FOUND`, `INVALID_STATE`, `INSUFFICIENT_FUNDS`, `IDEMPOTENCY_CONFLICT`, `BUSY` (retryable) or `INTERNAL`.

## 5. Permissions

The launcher sets `BRIDGE_IDENTITY`; the server looks up its role and nonprofit, and refuses to start if it is missing or unknown. No argument or stored text can change permissions. Another nonprofit's record returns `NOT_FOUND`, the same as a missing one.

This trusts whoever controls the launcher or database file. **In production**, an HTTP server would be an OAuth 2.1 resource server: validate the token's signature, issuer, audience and expiry against the existing provider, map (`iss`, `sub`) to a membership with nonprofit and role, check scope and role, and never pass the token onward.

## 6. Verification

88 tests pass (Python 3.12, macOS), covering transitions, calculations, insufficient funds, retries, roles, cross-nonprofit access, identity, invalid input and end-to-end MCP.

Competing approvals are tested with two processes over 20 runs, with a paused first approval that blocks the second, and with a negative control: without the transaction, $600 is committed against a $500 fund.

Requirement-to-code-to-test mapping: [TRACEABILITY.md](TRACEABILITY.md).

## 7. Method and AI use

Work ran in order: specification, database, domain rules, MCP layer, tests, demo ([PLAN.md](PLAN.md)). Delegated tasks name the spec sections, files and gate; the diff and test results are reviewed before the next task.

Claude Code wrote the drafts and code. Examples of checking it (more in [REPORT.md](REPORT.md)):

- **Specification:** it proposed string amounts and a create-only idempotency key; tests confirm both.
- **Implementation:** it chose the SDK's low-level server after reading the SDK source; the end-to-end test confirms the behaviour.
- **Debugging:** tests caught a newline accepted in an idempotency key, and manual use of MCP Inspector found errors hidden by a schema complaint. Both are fixed.

## 8. Assumptions and open questions

Assumed: one role and nonprofit per person; funds never expire or restrict purposes; rejection reason optional. To confirm with the business: separation of duties, spending limits, payment references, releasing unpayable approvals, and record retention.

## 9. Limitations and next priorities

- Fixture identities only; no audit table; no pagination.
- Approved funds cannot be released. SQLite allows one writer at a time.
- **Next:** audit log, pagination, then HTTP with OAuth and PostgreSQL.
