import json
from threading import Lock, Thread

from fastapi import APIRouter, Depends, HTTPException, Request

from app.services.auth import current_user
from app.services.evaluation import DIRECTORY, evaluate

router = APIRouter(dependencies=[Depends(current_user)])
lock = Lock()


@router.get("/evaluation")
def results():
    return [json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(DIRECTORY.glob("result-*.json"), key=lambda p: p.stat().st_mtime, reverse=True)]


@router.post("/evaluation", status_code=202)
def start(request: Request):
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Evaluation already running")
    state = request.app.state

    def run():
        try:
            evaluate(state.database, state.settings, state.text_model)
        finally:
            lock.release()

    Thread(target=run, daemon=True).start()
    return {"started": True}


@router.get("/usage")
def usage(request: Request):
    model = request.app.state.text_model
    with model.usage_lock:
        rows = list(model.usage)
    return {"providers": [{"provider": p.name, "model": p.model} for p in model.providers],
            "requests": rows[::-1]}
