# Emergency assistance funding (MCP server)

A headless MCP server over stdio for submitting, approving and paying assistance requests.

## Layout

```
docs/                 summary, flow diagram, specification, plan, traceability, report
src/bridge/
  domain/             business rules (no MCP code)
    contracts.py      tool names and JSON schemas
    service.py        entry point: validation, identity, role, transaction
    commands.py       state changes
    queries.py        reads and balances
    permissions.py    role table
    money.py          exact cent arithmetic
  storage/            schema.sql, transactions, seed data
  server/             MCP stdio adapter
  admin.py            reset command
  config.py, errors.py
tests/                unit/, service/, concurrency/, e2e/
scripts/demo.py       MCP client demonstration
scripts/call.py       call one tool as one identity
examples/             MCP client configuration
```

## Setup

Needs Python 3.11 or later (developed on 3.12).

```bash
python3.12 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.lock
```

```bash
.venv/bin/pip install --no-deps -e .
```

## Run

Create or reset the database (stop any running server first):

```bash
.venv/bin/python -m bridge.admin reset
```

Run the server as one identity (it waits for an MCP client on stdin):

```bash
BRIDGE_IDENTITY=cb_case .venv/bin/python -m bridge.server
```

| Variable | Meaning | Default |
|---|---|---|
| `BRIDGE_IDENTITY` | `cb_case`, `cb_manager`, `cb_finance`, `hh_case`, `hh_manager`, `hh_finance` | none (required) |
| `BRIDGE_DB` | Database file | `data/bridge.db` (relative to the working directory) |

For an MCP client, copy `examples/mcp-client.json` and replace the paths.

## Test and demo

```bash
.venv/bin/python -m pytest -q
```

```bash
.venv/bin/python scripts/demo.py
```

## Call tools by hand

The pattern is `identity [tool [name=value ...]]`. With no tool, it lists them.

```bash
.venv/bin/python scripts/call.py cb_case
```

```bash
.venv/bin/python scripts/call.py cb_case create_request participant_id=par_cb_1 fund_id=fund_cb_general purpose=Rent amount=300.00 idempotency_key=rent-dec-0001
```

Approve with `cb_manager approve_request request_id=...`, then pay with `cb_finance record_payment request_id=...`.

For a web UI, use MCP Inspector (needs Node.js; version 2.21.0 asks for Node 22.23.4+, 24.22.1+ or 26.12.1+):

```bash
npx @modelcontextprotocol/inspector@2.21.0 -e BRIDGE_IDENTITY=cb_case -e BRIDGE_DB="$PWD/data/bridge.db" .venv/bin/python -m bridge.server
```

Logs go to stderr and are not saved; add `2>> bridge.log` to keep them.

## Documents

- [Three-page summary](docs/SUMMARY.md) (start here)
- [Request flow diagram](docs/FLOW.md)
- [Specification](docs/SPEC.md) ([initial version](docs/history/SPEC-v1.md))
- [Implementation plan](docs/PLAN.md)
- [Requirement mapping](docs/TRACEABILITY.md)
- [Report: results, AI use, limitations](docs/REPORT.md)
