"""Task routes: list the saved tasks and delete one."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.schemas.task import StoredTask
from app.services import task_store

router = APIRouter(tags=["tasks"])


class TasksResponse(BaseModel):
    """Every stored task; the frontend splits them by bucket."""

    tasks: list[StoredTask]


@router.get("/api/tasks", response_model=TasksResponse)
def list_tasks() -> TasksResponse:
    """Return the saved tasks, oldest first."""
    return TasksResponse(tasks=task_store.list_tasks())


@router.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: str) -> None:
    """Delete one task (the X on the card)."""
    if not task_store.delete_task(task_id):
        raise HTTPException(status_code=404, detail="No task with that id.")
