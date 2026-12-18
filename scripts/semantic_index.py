"""Download once, build, and benchmark the CPU-only MiniLM index."""

import argparse
import hashlib
import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import Settings
from app.core.database import Database
from app.retrieval.semantic import MODEL_ID, REVISION, MODEL_HASHES, MiniLM, SemanticSearch, build_index

FILES = {"onnx/model.onnx": MODEL_HASHES["model.onnx"], "tokenizer.json": MODEL_HASHES["tokenizer.json"]}


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download_model(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for remote, expected in FILES.items():
        path = directory / Path(remote).name
        if not path.exists() or digest(path) != expected:
            staged = path.with_suffix(".part")
            try:
                url = f"https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{remote}?download=true"
                with urllib.request.urlopen(url, timeout=30) as response, staged.open("wb") as stream:
                    deadline = time.monotonic() + 180
                    while block := response.read(1024 * 1024):
                        if time.monotonic() > deadline:
                            raise TimeoutError("model download exceeded time budget")
                        stream.write(block)
                if digest(staged) != expected:
                    raise ValueError(f"Checksum mismatch for {remote}")
                staged.replace(path)
            finally:
                staged.unlink(missing_ok=True)
        hashes[path.name] = expected
    (directory / "manifest.json").write_text(json.dumps(
        {"model": MODEL_ID, "revision": REVISION, "files": hashes}, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("download", "build", "benchmark"))
    parser.add_argument("--top-k", type=int, default=10)
    args = parser.parse_args()
    model_dir = ROOT / "data/processed/minilm"
    index_path = ROOT / "data/processed/semantic.npz"
    if args.command == "download":
        download_model(model_dir)
        print("Pinned model files verified")
        return
    encoder = MiniLM(model_dir)
    database = Database(ROOT / Settings().database_path)
    try:
        start = time.perf_counter()
        if args.command == "build":
            with database.sessions() as session:
                result = build_index(session, index_path, encoder)
            print(json.dumps({**result, "seconds": round(time.perf_counter()-start, 3),
                              "index_bytes": index_path.stat().st_size}))
            return
        search = SemanticSearch(index_path, encoder)
        cases = json.loads((ROOT / "evaluation/retrieval_smoke.json").read_text(encoding="utf-8"))
        cases += json.loads((ROOT / "evaluation/semantic_smoke.json").read_text(encoding="utf-8"))
        with database.sessions() as session:
            search.search(session, "identity theft", args.top_k)  # warm model
        timings, success, evaluated = [], 0, 0
        for case in cases:
            with database.sessions() as session:
                start = time.perf_counter()
                hits = search.search(session, case["question"], args.top_k)
                ms = (time.perf_counter()-start)*1000
            timings.append(ms)
            ids = [hit.section_id for hit in hits]
            expected = case.get("top")
            if expected:
                evaluated += 1
                success += expected in ids
            print(json.dumps({"case": case["id"], "ms": round(ms, 2),
                              "expected_rank": ids.index(expected)+1 if expected in ids else None,
                              "top_section": ids[0] if ids else None}))
        print(json.dumps({"top_k": args.top_k, "hits": success, "evaluated": evaluated,
                          "queries": len(cases), "median_ms": round(statistics.median(timings), 2),
                          "p95_ms": round(statistics.quantiles(timings, n=20, method="inclusive")[18], 2)}))
    finally:
        database.engine.dispose()


if __name__ == "__main__":
    main()
