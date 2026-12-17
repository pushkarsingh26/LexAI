"""Import the processed legal corpus into the configured SQLite database."""

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings
from app.core.database import Database
from app.ingestion.store_corpus import import_corpus


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=ROOT / "data/sources.json")
    parser.add_argument("--provisions", type=Path, default=ROOT / "data/processed/provisions.jsonl")
    args = parser.parse_args()
    path = ROOT / Settings().database_path
    path.parent.mkdir(parents=True, exist_ok=True)
    database = Database(path)
    try:
        database.initialize_schema()
        print(json.dumps(import_corpus(database, args.registry, args.provisions)))
    except (OSError, ValueError, KeyError, TypeError, SQLAlchemyError) as error:
        print(f"Corpus ingestion failed: {error}", file=sys.stderr)
        return 1
    finally:
        database.engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
