"""Exposes the domain service as MCP tools."""

import json

import anyio
from mcp import types
from mcp.server.lowlevel import Server

from ..domain.contracts import TOOLS
from ..domain.service import Service
from ..errors import DomainError


def build_server(service: Service) -> Server:
    async def list_tools(context, params) -> types.ListToolsResult:
        return types.ListToolsResult(tools=[
            types.Tool(
                name=tool.name,
                description=tool.description,
                input_schema=tool.input_schema,
                output_schema=tool.output_schema,
                annotations=types.ToolAnnotations(read_only_hint=not tool.writes),
            )
            for tool in TOOLS.values()
        ])

    async def call_tool(context, params) -> types.CallToolResult:
        try:
            payload = await anyio.to_thread.run_sync(service.call, params.name, params.arguments)
            failed = False
        except DomainError as error:
            payload, failed = error.to_dict(), True
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=json.dumps(payload))],
            # Errors are text only: some clients check structured content against the
            # output schema even when is_error is set (SPEC 5.3).
            structured_content=None if failed else payload,
            is_error=failed,
        )

    return Server("bridge-assistance", on_list_tools=list_tools, on_call_tool=call_tool)
