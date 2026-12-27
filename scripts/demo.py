"""MCP client demonstration: discover, create, approve, pay, summarise.

Usage: python scripts/demo.py
Resets its own database (data/demo.db), then starts one server per identity over stdio.
"""

import json
import os
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path

import anyio
from mcp import Client, StdioServerParameters

DB = Path(__file__).resolve().parents[1] / "data" / "demo.db"


@asynccontextmanager
async def connect(identity):
    env = {**os.environ, "BRIDGE_DB": str(DB), "BRIDGE_IDENTITY": identity}
    server = StdioServerParameters(command=sys.executable, args=["-m", "bridge.server"], env=env)
    async with Client(server) as client:
        print(f"\n=== connected as {identity} ===")
        yield client


async def call(client, tool, args=None):
    result = await client.call_tool(tool, args or {})
    print(f"\n> {tool} {json.dumps(args or {})}")
    print(json.dumps(result.structured_content, indent=2))
    if result.is_error:
        raise SystemExit(f"{tool} failed")
    return result.structured_content


async def main():
    async with connect("cb_case") as case:
        print("Tools:", ", ".join(t.name for t in (await case.list_tools()).tools))
        await call(case, "list_participants")
        await call(case, "list_funds")
        created = await call(case, "create_request", {
            "participant_id": "par_cb_1", "fund_id": "fund_cb_general",
            "purpose": "December rent", "amount": "300.00", "idempotency_key": "demo-rent-0001",
        })
    request = {"request_id": created["request"]["request_id"]}

    async with connect("cb_manager") as manager:
        await call(manager, "approve_request", request)
        await call(manager, "get_funding_summary", {"fund_id": "fund_cb_general"})

    async with connect("cb_finance") as finance:
        await call(finance, "record_payment", request)
        await call(finance, "record_payment", request)  # retry: replayed, no second payment
        await call(finance, "get_funding_summary", {"fund_id": "fund_cb_general"})


if __name__ == "__main__":
    subprocess.run([sys.executable, "-m", "bridge.admin", "reset"],
                   env={**os.environ, "BRIDGE_DB": str(DB)}, check=True)
    anyio.run(main)
