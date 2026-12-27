"""AC-10, AC-13, AC-15: real server processes driven by a real MCP client over stdio."""

import json
import os
import subprocess
import sys
from contextlib import asynccontextmanager

import anyio
import pytest
from mcp import Client, StdioServerParameters

from conftest import request_args


def _env(db_path, identity):
    env = {**os.environ, "BRIDGE_DB": str(db_path)}
    env.pop("BRIDGE_IDENTITY", None)
    if identity is not None:
        env["BRIDGE_IDENTITY"] = identity
    return env


@asynccontextmanager
async def connect(db_path, identity):
    server = StdioServerParameters(command=sys.executable, args=["-m", "bridge.server"],
                                   env=_env(db_path, identity))
    async with Client(server, read_timeout_seconds=30) as client:
        yield client


def error_code(result):
    assert result.is_error
    assert result.structured_content is None  # would not match the tool's output schema
    return json.loads(result.content[0].text)["error"]["code"]


async def call(client, tool, args=None):
    result = await client.call_tool(tool, args or {})
    assert not result.is_error, result.content
    return result.structured_content


def test_ac15_full_workflow_over_mcp(db_path):
    async def scenario():
        async with connect(db_path, "cb_case") as case:
            tools = (await case.list_tools()).tools
            assert len(tools) == 9
            assert all(t.input_schema and t.output_schema and t.description for t in tools)
            created = await call(case, "create_request", request_args())
            request_id = {"request_id": created["request"]["request_id"]}

            refused = await case.call_tool("approve_request", request_id)
            assert error_code(refused) == "FORBIDDEN"
            bad = await case.call_tool("create_request", {**request_args(), "amount": 300})
            assert error_code(bad) == "INVALID_INPUT"

        async with connect(db_path, "cb_manager") as manager:
            await call(manager, "approve_request", request_id)
        async with connect(db_path, "cb_finance") as finance:
            await call(finance, "record_payment", request_id)

        # A new process reads what the others wrote.
        async with connect(db_path, "cb_case") as case:
            fund = (await call(case, "get_funding_summary", {"fund_id": "fund_cb_general"}))["funds"][0]
            assert (fund["committed"], fund["paid"], fund["available"]) == ("0.00", "300.00", "9700.00")
            assert (await call(case, "get_request", request_id))["request"]["status"] == "paid"

    anyio.run(scenario)


def test_ac13_two_servers_approve_at_once(db_path):
    async def scenario():
        async with connect(db_path, "cb_case") as case:
            ids = [(await call(case, "create_request", request_args("300.00", "fund_cb_transit")))
                   ["request"]["request_id"] for _ in range(2)]
        async with connect(db_path, "cb_manager") as one, connect(db_path, "cb_manager") as two:
            results = []

            async def approve(client, request_id):
                results.append(await client.call_tool("approve_request", {"request_id": request_id}))

            async with anyio.create_task_group() as group:
                group.start_soon(approve, one, ids[0])
                group.start_soon(approve, two, ids[1])
        codes = sorted(error_code(r) if r.is_error else "OK" for r in results)
        assert codes == ["INSUFFICIENT_FUNDS", "OK"]

    anyio.run(scenario)


@pytest.mark.parametrize("identity", [None, "", "nobody"])
def test_ac10_server_refuses_to_start(db_path, identity):
    done = subprocess.run([sys.executable, "-m", "bridge.server"], env=_env(db_path, identity),
                          input="", capture_output=True, text=True, timeout=30)
    assert done.returncode != 0
    assert done.stdout == ""
    assert "BRIDGE_IDENTITY" in done.stderr


def test_server_does_not_create_a_database(tmp_path):
    missing = tmp_path / "none.db"
    done = subprocess.run([sys.executable, "-m", "bridge.server"], env=_env(missing, "cb_case"),
                          input="", capture_output=True, text=True, timeout=30)
    assert done.returncode != 0 and not missing.exists()
