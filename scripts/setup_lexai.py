"""Install or launch LexAI from a source checkout using the pinned dependencies."""
from __future__ import annotations

import argparse
import json
import hashlib
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / "backend/.venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
NPM = "npm.cmd" if os.name == "nt" else "npm"


def run(*args: str | Path, cwd: Path = ROOT) -> None:
    print(f"Running {args[0]} {' '.join(map(str, args[1:]))}", flush=True)
    subprocess.run([str(arg) for arg in args], cwd=cwd, check=True)


def reuse_cache(cache: Path) -> None:
    """Copy only public corpus and model artifacts, leaving local files intact."""
    registry = json.loads((ROOT / "data/sources.json").read_text(encoding="utf-8"))
    paths = [Path(document["local_path"]) for document in registry["documents"]]
    paths += [Path("data/processed") / item for item in (
        "provisions.jsonl", "parsing_report.json", "source_notes.json", "semantic.npz",
        "minilm/model.onnx", "minilm/tokenizer.json", "minilm/manifest.json",
    )]
    for relative in paths:
        source, target = cache / relative, ROOT / relative
        if source.is_file() and not source.is_symlink() and not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)


def install(cache: Path | None) -> None:
    start = time.monotonic()
    if not (ROOT / ".env").exists():
        shutil.copyfile(ROOT / ".env.example", ROOT / ".env")
    if not PYTHON.exists():
        run(sys.executable, "-m", "venv", VENV)
    run(PYTHON, "-m", "pip", "install", "--disable-pip-version-check", "--timeout", "30",
        "--retries", "2", "-r", "backend/requirements.txt", "-r", "scripts/requirements-corpus.txt",
        "-r", "scripts/requirements-parser.txt", "-r", "scripts/requirements-semantic.txt")
    run(NPM, "ci", "--no-audit", "--no-fund", "--fetch-retries=2", "--fetch-timeout=60000", cwd=ROOT / "frontend")
    if cache:
        reuse_cache(cache)
    if not (ROOT / "data/processed/provisions.jsonl").is_file():
        registry = json.loads((ROOT / "data/sources.json").read_text(encoding="utf-8"))
        for document in registry["documents"]:
            source = ROOT / document["local_path"]
            if source.exists():
                with source.open("rb") as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != document["sha256"]:
                        raise RuntimeError(f"Existing corpus file differs from registry: {source}")
        run(PYTHON, "scripts/download_corpus.py")
        run(PYTHON, "scripts/parse_corpus.py")
    run(PYTHON, "scripts/ingest_corpus.py")
    run(PYTHON, "scripts/semantic_index.py", "download")
    run(PYTHON, "scripts/semantic_index.py", "build")
    print(f"Installation complete in {time.monotonic() - start:.1f} seconds.")
    print(f"Create the initial account once: \"{PYTHON}\" backend/create_account.py")
    print("Configure your own provider credentials in .env, then run the launcher.")


def interrupt(_signum, _frame) -> None:
    raise KeyboardInterrupt


def launch() -> None:
    if os.name == "nt":
        signal.signal(signal.SIGBREAK, interrupt)
    if not PYTHON.is_file() or not (ROOT / "frontend/node_modules").is_dir():
        raise RuntimeError("Run the installer before starting LexAI.")
    processes: list[subprocess.Popen] = []
    try:
        processes.append(subprocess.Popen(
            [str(PYTHON), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
            cwd=ROOT / "backend",
        ))
        processes.append(subprocess.Popen(
            ["node", str(ROOT / "frontend/node_modules/vite/bin/vite.js"),
             "--host", "127.0.0.1", "--port", "5173", "--strictPort"],
            cwd=ROOT / "frontend",
        ))
        print("LexAI starting at http://127.0.0.1:5173. API: http://127.0.0.1:8000. Press Ctrl+C to stop.", flush=True)
        while True:
            for process in processes:
                if process.poll() is not None:
                    raise RuntimeError(f"A server exited with code {process.returncode}. Check its output.")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("Stopping LexAI...")
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("install", "launch"))
    parser.add_argument("--cache", type=Path, help="Existing LexAI checkout containing public corpus/model artifacts")
    options = parser.parse_args()
    try:
        if options.command == "install":
            install(options.cache)
        else:
            launch()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"LexAI failed: {error}. Correct the error and retry; existing database and .env are retained.")
