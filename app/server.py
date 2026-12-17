"""Web server: the page, the reading endpoint, and an honest list of model calls.

    python -m app.server            then open http://localhost:8000
"""
from __future__ import annotations

import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

from .engine import MAX_EVENTS, Engine, split_events
from .library import Library
from .param2 import MODEL_ID, ModelUnavailable, Param2

WEB = Path(__file__).resolve().parent.parent / "web"
state: dict = {"model": "starting"}


def _warm_up() -> None:
    state["model"] = "ready" if state["param2"].warm_up() else "saved-only"


@asynccontextmanager
async def lifespan(_: FastAPI):
    state["param2"] = Param2()
    state["library"] = Library()
    try:
        state["engine"] = Engine(state["library"], state["param2"])  # library vectors are saved, so no model call
    except Exception as e:
        raise SystemExit("data/vectors.npz is missing or older than data/*.yaml. "
                         f"Run: python scripts/build_vectors.py  ({type(e).__name__}: {str(e).splitlines()[0][:160]})") from e
    threading.Thread(target=_warm_up, daemon=True).start()       # the page opens while the model loads
    yield


app = FastAPI(title="Agli Chaal", lifespan=lifespan, docs_url=None, redoc_url=None)


@app.middleware("http")
async def revalidate(request, call_next):
    """Browsers must check for a newer page, script or style each time, so an update is never half-loaded."""
    response = await call_next(request)
    response.headers.setdefault("Cache-Control", "no-cache")
    return response


class Event(BaseModel):
    """Either what the user typed, or a move they tapped."""
    text: str | None = Field(None, max_length=1500)
    script: str | None = None
    move: str | None = None

    @model_validator(mode="after")
    def one_kind(self):
        if bool(self.text and self.text.strip()) == bool(self.script and self.move):
            raise ValueError("Send either text, or script and move.")
        return self


class ReadRequest(BaseModel):
    events: list[Event] = Field(min_length=1, max_length=40)


@app.get("/api/library")
def library():
    return state["library"].public()


@app.get("/api/status")
def status():
    return {"model": state["model"], "reason": state["param2"].error, "name": MODEL_ID}


@app.post("/api/read")
def read(request: ReadRequest):
    events: list[dict] = []
    for e in request.events:
        if e.text:
            events += [{"text": t} for t in split_events(e.text)]
        else:
            events.append({"script": e.script, "move": e.move})
    try:
        return state["engine"].read(events[-MAX_EVENTS:])
    except KeyError as e:
        raise HTTPException(422, f"Unknown move {e}") from e
    except ModelUnavailable as e:
        raise HTTPException(503, str(e)) from e
    except Exception as e:  # e.g. weights not downloaded, network down: the page explains and offers taps
        state["param2"].error = f"{type(e).__name__}: {str(e).splitlines()[0][:200]}"
        raise HTTPException(503, "Param 2 could not be reached.") from e


@app.get("/api/model-calls")
def model_calls():
    """Every call to an AI model since the server started. Texts are never recorded."""
    p = state["param2"]
    return {"only_model": MODEL_ID, "total_calls": p.total_calls, "recent": list(p.calls)}


app.mount("/", StaticFiles(directory=WEB, html=True), name="web")


def main() -> None:
    import uvicorn
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000")))


if __name__ == "__main__":
    main()
