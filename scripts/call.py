"""Call one tool as one identity, over MCP.

Usage: python scripts/call.py IDENTITY [TOOL [name=value ...]]
With no TOOL, lists the tools.
"""

import os
import sys

import anyio
from mcp import Client, StdioServerParameters


async def main(identity, tool=None, *pairs):
    env = {**os.environ, "BRIDGE_IDENTITY": identity}
    server = StdioServerParameters(command=sys.executable, args=["-m", "bridge.server"], env=env)
    async with Client(server) as client:
        if tool is None:
            for t in (await client.list_tools()).tools:
                print(f"{t.name} - {t.description}")
            return
        result = await client.call_tool(tool, dict(pair.split("=", 1) for pair in pairs))
        print(result.content[0].text)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    anyio.run(main, *sys.argv[1:])
