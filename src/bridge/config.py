"""Launcher configuration, read from the environment."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    db_path: Path
    staff_id: str | None


def load() -> Config:
    return Config(
        db_path=Path(os.environ.get("BRIDGE_DB", "data/bridge.db")),
        staff_id=os.environ.get("BRIDGE_IDENTITY") or None,
    )
