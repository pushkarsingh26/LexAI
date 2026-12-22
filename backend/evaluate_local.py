import argparse
from pathlib import Path

from app.core.config import Settings, PROJECT_ROOT
from app.core.database import Database
from app.services.evaluation import evaluate
from app.services.llm import TextModel
parser = argparse.ArgumentParser()
parser.add_argument("--resume", type=Path)
args = parser.parse_args()
settings = Settings()
database = Database(PROJECT_ROOT / settings.database_path)
model = TextModel(settings)
try:
    result = evaluate(database, settings, model, resume=args.resume)
    print(result["metrics"], flush=True)
finally:
    model.close()
    database.engine.dispose()
