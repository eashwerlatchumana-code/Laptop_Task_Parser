"""Model routes: report, load and unload the LM Studio model."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.model_service import is_model_loaded, load_model, start_server, unload_model

router = APIRouter(tags=["model"])


class ModelStatus(BaseModel):
    """Whether the LM Studio server answers and whether the model is loaded."""

    server_running: bool
    loaded: bool


class ModelState(BaseModel):
    """The loaded state after a load or unload call."""

    loaded: bool


@router.get("/api/model/status", response_model=ModelStatus)
def model_status() -> ModelStatus:
    """Report the server and model state.

    is_model_loaded() raises RuntimeError when the server is not running.
    """
    try:
        loaded = is_model_loaded()
    except RuntimeError:
        return ModelStatus(server_running=False, loaded=False)
    return ModelStatus(server_running=True, loaded=loaded)


def _server_running() -> bool:
    """is_model_loaded() raises RuntimeError when LM Studio is not answering."""
    try:
        is_model_loaded()
        return True
    except RuntimeError:
        return False


@router.post("/api/model/load", response_model=ModelState)
def model_load() -> ModelState:
    """Start LM Studio if it is not running, then load the model."""
    try:
        if not _server_running():
            start_server()
        load_model()
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return ModelState(loaded=True)


@router.post("/api/model/unload", response_model=ModelState)
def model_unload() -> ModelState:
    """Unload every loaded instance of the model."""
    try:
        unload_model()
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return ModelState(loaded=False)
