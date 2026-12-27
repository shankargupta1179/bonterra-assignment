"""stdio entry point: python -m bridge.server"""

import logging
import sys

import anyio
from mcp.server.stdio import stdio_server

from .. import config
from ..domain.service import Service
from ..storage import database
from .app import build_server


def startup_error(settings: config.Config) -> str | None:
    if not settings.db_path.is_file():
        return f"No database at {settings.db_path}. Run: python -m bridge.admin reset"
    if settings.staff_id is None:
        return "BRIDGE_IDENTITY is not set."
    with database.transaction(settings.db_path, write=False) as db:
        if database.find_staff(db, settings.staff_id) is None:
            return "BRIDGE_IDENTITY is not a known staff identity."
    return None


async def serve(settings: config.Config) -> None:
    server = build_server(Service(settings.db_path, settings.staff_id))
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def main() -> int:
    # stdout carries the MCP protocol, so all logging goes to stderr.
    logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    settings = config.load()
    problem = startup_error(settings)
    if problem:
        print(f"bridge: {problem}", file=sys.stderr)
        return 1
    anyio.run(serve, settings)
    return 0


if __name__ == "__main__":
    sys.exit(main())
