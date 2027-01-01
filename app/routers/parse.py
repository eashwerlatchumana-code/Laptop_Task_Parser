"""Parse route: turn the user's free text into tasks."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

from app.errors import (
    EmptyTextError,
    InvalidReplyError,
    ModelNotLoadedError,
    ModelResponseError,
    ModelTimeoutError,
    ModelUnreachableError,
)
from app.schemas.task import StoredTask
from app.services import task_store
from app.services.parser_service import parse_text

router = APIRouter(tags=["parse"])

# Service exception type -> HTTP status. The type is the contract, never the message.
ERROR_STATUS: dict[type[Exception], int] = {
    EmptyTextError: 422,
    ModelNotLoadedError: 503,
    ModelUnreachableError: 503,
    ModelTimeoutError: 504,
    ModelResponseError: 502,
    InvalidReplyError: 502,
}


class ParseRequest(BaseModel):
    """The body of POST /api/parse."""

    text: str

    @field_validator("text")
    @classmethod
    def _strip_and_check(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("The text is empty.")
        return stripped


class ParseResponse(BaseModel):
    """The tasks the parser extracted, as saved in the store."""

    tasks: list[StoredTask]


@router.post("/api/parse", response_model=ParseResponse)
def parse(request: ParseRequest) -> ParseResponse:
    """Parse the user's text into tasks."""
    try:
        tasks = parse_text(request.text)
    except tuple(ERROR_STATUS) as error:
        raise HTTPException(
            status_code=ERROR_STATUS[type(error)], detail=str(error)
        ) from error
    return ParseResponse(tasks=task_store.add_tasks(tasks))
