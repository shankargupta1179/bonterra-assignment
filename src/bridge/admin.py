"""Administration commands, separate from server startup: python -m bridge.admin reset"""

import sys

from . import config
from .storage import seed


def main(argv: list[str]) -> int:
    if argv != ["reset"]:
        print("usage: python -m bridge.admin reset", file=sys.stderr)
        return 2
    path = config.load().db_path
    seed.reset(path)
    print(f"Database reset and seeded at {path}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
