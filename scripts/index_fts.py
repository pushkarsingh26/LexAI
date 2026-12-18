"""Rebuild legal FTS5 projections in the configured SQLite database."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings
from app.core.database import Database


if __name__ == "__main__":
    database = Database(ROOT / Settings().database_path)
    try:
        print(json.dumps(database.initialize_schema()))
    finally:
        database.engine.dispose()
