"""Measure the Day 1 lexical baseline and FTS5 retrieval without model calls."""

import argparse
import json
import statistics
import sys
from pathlib import Path
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings
from app.core.database import Database
from app.retrieval import legal
from app.retrieval.fts import retrieve_fts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=("lexical", "fts5", "hybrid"), required=True)
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.runs <= 30:
        parser.error("--runs must be between 1 and 30")
    settings = Settings()
    database = Database(ROOT / settings.database_path)
    cases = json.loads((ROOT / "evaluation/retrieval_smoke.json").read_text(encoding="utf-8"))
    method = {"lexical": legal.retrieve_lexical, "fts5": retrieve_fts, "hybrid": legal.retrieve}[args.method]
    if args.method == "hybrid":
        cases += json.loads((ROOT / "evaluation/semantic_smoke.json").read_text(encoding="utf-8"))
    timings, results = [], []
    try:
        for case in cases:
            elapsed = []
            for trial in range(args.runs + 1):
                with database.sessions() as session:
                    start = perf_counter_ns()
                    evidence, supported = method(session, case["question"], 4, 3200)
                    ms = (perf_counter_ns() - start) / 1_000_000
                if trial:
                    elapsed.append(ms)
            ids = [item.section_id for item in evidence]
            passed = (
                supported == case.get("supported", supported)
                and ("top" not in case or bool(ids) and ids[0] == case["top"])
                and set(case.get("contains", [])) <= set(ids)
            )
            timings.extend(elapsed)
            results.append({"id": case["id"], "passed": passed, "supported": supported,
                            "results": ids, "median_ms": round(statistics.median(elapsed), 3)})
        print(json.dumps({
            "method": args.method, "cases": len(cases), "runs_per_case": args.runs,
            "passed": sum(row["passed"] for row in results),
            "median_ms": round(statistics.median(timings), 3),
            "p95_ms": round(statistics.quantiles(timings, n=20, method="inclusive")[18], 3),
            "results": results,
        }, indent=2))
    finally:
        database.engine.dispose()


if __name__ == "__main__":
    main()
