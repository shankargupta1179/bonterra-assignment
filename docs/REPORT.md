# Report

## Results (27 December 2026, Python 3.12.16, macOS)

- `pytest -q`: **88 passed**, 0 failed, none skipped, in the project and in a clean copy installed from `requirements.lock`.
- `scripts/demo.py`: exit 0; ends with committed 0.00, paid 300.00, available 9700.00.
- **Not run:** other operating systems or Python versions, third-party MCP clients in the automated tests (Inspector was tried by hand), load testing.

## Competing approvals

Each command runs in one `BEGIN IMMEDIATE` transaction, so the write lock is taken before funds are read. Verified four ways (`tests/concurrency`, `tests/e2e`):

1. Two processes approve together, 20 runs: always one success and one `INSUFFICIENT_FUNDS`.
2. A first approval is paused after its funds check; the second stays blocked, then fails.
3. Negative control: with the transaction removed, both succeed and 600.00 is committed against 500.00.
4. Two real MCP server processes approve at once. This one can pass by luck of timing, so it is supporting evidence; 2 and 3 are the proof.

## AI-assisted approach

Claude Code (Claude Sonnet 5.6) analysed the brief, drafted the spec and plan, and wrote the code and tests.

| Area | Context | Suggestion or change | Evidence checked |
|---|---|---|---|
| Specification | "Analyse the product requirement doc", then "Draft it in Python" | Amounts as decimal strings (an integer cents field invites a model to send `300` meaning dollars); idempotency key for create only, since other commands are protected by state | Tests `ac05`, `ac06`, `ac11`, `ac12` |
| Implementation | Spec 5.3 needs an exact error envelope; plan task T1 | Use the SDK's low-level server and validate with our own schemas. Read the installed SDK 2.4.1 source first: the client validates output only on success | `test_ac15` receives `FORBIDDEN` and `INVALID_INPUT` through a real client |
| Verification | First test run: 87 passed, 1 failed | **Correction:** an idempotency key ending in a newline was accepted. The AI had noted that `$` allows this and used `fullmatch` for amounts only. Added it for keys | `test_ac11_invalid_create_input` failed before the fix and passes after |

**Second correction (manual testing):** v1 put errors in `structuredContent`. The SDK client skips validation on errors, so the tests passed, but MCP Inspector validated it and showed a schema complaint instead of `NOT_FOUND`. Errors are now text only, and `test_ac15` asserts it.

**Usability change (manual testing):** validation errors named schema rules (`failed the 'pattern' rule`). They now say what to send instead; codes are unchanged.

## Known limitations

- Identity is a fixture chosen by the launcher; anyone who controls it or the database file is trusted.
- No pagination. No way to release approved funds (cancellation is out of scope).
- Refused actions are only logged to stderr; there is no audit table. A caller-supplied request ID is logged as sent.
- Reset deletes the database, so servers must be stopped first.
- SQLite serialises all writers and needs a local disk.
- Written documentation is longer than the requested three pages.

## Next priorities

1. Audit table of decisions and refusals.
2. Pagination for `list_requests`.
3. HTTP transport with OAuth token validation (Spec 9) and a server database with row locks.
