"""Pydantic models for the task parser.

These models are the contract between the model's JSON reply and the rest of
the app. The JSON schema sent to LM Studio is generated from them, and the
reply is validated against them before anything is returned to the caller.
"""

from datetime import datetime
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field

# Closed category list: a fixed set can be checked, free text cannot.
# "unknown" is the model's answer when it cannot tell; parse_text drops those tasks.
Category = Literal[
    "work",
    "study",
    "coding",
    "ai_learning",
    "personal",
    "admin",
    "other",
    "unknown",
]
CATEGORIES: tuple[str, ...] = get_args(Category)

Bucket = Literal["current", "sidequest"]


class Task(BaseModel):
    """One task extracted from the user's text."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    duration_min: int | None = Field(ge=1)
    category: Category
    bucket: Bucket


class TaskList(BaseModel):
    """The full reply shape the model must return."""

    model_config = ConfigDict(extra="forbid")

    tasks: list[Task] = Field(min_length=1)


class StoredTask(Task):
    """A task as it is kept in data/tasks.json."""

    id: str
    created_at: datetime
