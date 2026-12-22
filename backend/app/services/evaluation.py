import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from app.core.config import PROJECT_ROOT, Settings
from app.services.llm import ProviderUnavailable, TextModel
from app.services.research import UnverifiedAnswer, run_research

logger = logging.getLogger("lexai.evaluation")
DIRECTORY = PROJECT_ROOT / "data/evaluation"


def metrics(rows: list[dict]) -> dict:
    answers = [r for r in rows if r["expected_outcome"] == "answer"]
    refusals = [r for r in rows if r["expected_outcome"] == "refusal"]
    return {
        "completed": len(rows), "total": 40,
        "citation_accuracy": sum(r["correct"] for r in answers) / 34,
        "retrieval_accuracy": sum(r["retrieval_hit"] for r in answers) / 34,
        "refusal_rate": sum(r["status"] == "unsupported" for r in rows) / 40,
        "correct_refusal_rate": sum(r["status"] == "unsupported" for r in refusals) / 6,
        "false_refusals": sum(r["status"] == "unsupported" for r in answers),
        "provider_failures": sum(r["status"] == "provider_failure" for r in rows),
        "failed_cases": sum(r["status"].endswith("failure") for r in rows),
        "mean_latency_ms": round(sum(r["latency_ms"] for r in rows) / max(1, len(rows))),
    }


def evaluate(database, settings: Settings, model: TextModel, directory: Path = DIRECTORY,
             resume: Path | None = None) -> dict:
    cases = json.loads((DIRECTORY / "questions.json").read_text(encoding="utf-8"))
    result = (json.loads(resume.read_text(encoding="utf-8")) if resume else
              {"id": uuid4().hex, "timestamp": datetime.now(timezone.utc).isoformat(), "rows": [], "running": True})
    result["running"] = True
    completed = {row["id"] for row in result["rows"]}
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"result-{result['id']}.json"

    def save():
        result["metrics"] = metrics(result["rows"])
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        temp.replace(path)

    save()
    for case in cases:
        if case["id"] in completed:
            continue
        start = perf_counter()
        ids = []
        row = {**case, "actual_ids": [], "retrieved_ids": ids}
        try:
            with database.sessions() as session:
                response = run_research(session, settings, model, case["question"], persist=False, retrieved_ids=ids)
            row.update(status=response.status, actual_ids=[c.provision_id for c in response.citations],
                       provider=response.provider, model=response.model,
                       citations=[c.model_dump() for c in response.citations])
        except ProviderUnavailable as error:
            row.update(status="provider_failure", reason_code=error.reason_code.value,
                       provider=error.provider, model=error.model)
        except UnverifiedAnswer as error:
            row.update(status="verification_failure", reason_code=error.reason_code.value,
                       provider=error.provider, model=error.model)
        except Exception as error:
            logger.error("Evaluation %s failed: %s", case["id"], type(error).__name__)
            row["status"] = "internal_failure"
        expected = set(case["expected_provision_ids"])
        row["retrieval_hit"] = bool(expected) and expected.issubset(ids)
        row["correct"] = (row["status"] == "answered" and set(row["actual_ids"]) == expected
                          if case["expected_outcome"] == "answer" else row["status"] == "unsupported")
        row["latency_ms"] = round((perf_counter() - start) * 1000)
        result["rows"].append(row)
        save()
    result["running"] = False
    save()
    return result
