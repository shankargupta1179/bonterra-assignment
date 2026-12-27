# Implementation plan

Tasks run in order. A task starts only when its dependencies pass their gates. `SPEC.md` is the source of truth.

| Task | Depends on | Done when | Verification gate |
|---|---|---|---|
| T1 Skeleton and SDK spike | | Pinned dependencies install; one dummy tool served over stdio | A client confirms the `isError` error shape of SPEC 5.3 works with this SDK |
| T2 Schema and reset (`storage/`, `admin.py`) | T1 | Tables, constraints and seed data exist | Reset twice gives the same state; a cross-nonprofit insert fails |
| T3 Domain rules (`domain/`) | T2 | All commands and reads work without MCP | AC-01 to 09, 11, 12, 14, 16 pass at service level |
| T4 Concurrency test | T3 | AC-13 runs with two processes | Passes 20 runs; a negative-control test without the transaction overspends |
| T5 MCP layer (`server/`) | T3 | Nine tools with schemas; identity handling; stderr logging | AC-10, 11, 15 pass through a real stdio client |
| T6 Demo and README | T5 | `demo.py` resets, discovers, creates, approves, pays, summarises | Runs from a clean checkout using only README commands |
| T7 Evidence | T4, T6 | Requirement map, test output, AI notes, limitations | Every R-ID names code and a test, or is marked not covered |

**Time budget** (three hours of active work, including analysis and specification): specification 45 min, T1–T3 60 min, T4–T5 45 min, T6–T7 30 min. If time runs short, cut polish and report gaps. Keep T4 and the end-to-end test.

## Delegating to an AI coding agent

**Scope** one task at a time. Each brief names the SPEC sections and AC IDs, the files it may change, and the gate. The agent may not change `SPEC.md`, weaken or delete a test, or add dependencies or features. Where the spec is silent, it stops and asks.

**Review** every task before the next one:

1. Read the diff against the cited spec sections, and reject changes outside the brief.
2. Run the gate myself; an agent's report that tests pass is not evidence.
3. Check the risky points by hand: every query filters by `org_id`, every command is inside `BEGIN IMMEDIATE`, no `float` touches money, nothing prints to stdout.
4. Confirm tests assert stored state, not only return values.

A behaviour change updates `SPEC.md` and its revision log first, then the tests, then the code.
