"""JSON file store for the parsed tasks.

Every task the parser returns is appended to data/tasks.json, so the widget
shows the past tasks when it opens. The file is plain JSON: edit or delete it
by hand whenever you want to clear history.
"""

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.schemas.task import StoredTask, Task

TASKS_PATH = Path(__file__).resolve().parents[2] / "data" / "tasks.json"

# The route handlers run in a thread pool, so two requests can touch the file
# at the same time.
_lock = threading.Lock()


def _read() -> list[StoredTask]:
    if not TASKS_PATH.exists():
        return []
    payload = json.loads(TASKS_PATH.read_text(encoding="utf-8"))
    return [StoredTask.model_validate(item) for item in payload.get("tasks", [])]


def _write(tasks: list[StoredTask]) -> None:
    TASKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {"tasks": [task.model_dump(mode="json") for task in tasks]}
    temp_path = TASKS_PATH.with_suffix(".tmp")
    temp_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temp_path.replace(TASKS_PATH)


def list_tasks() -> list[StoredTask]:
    """Return every stored task, oldest first."""
    with _lock:
        return _read()


def add_tasks(tasks: list[Task]) -> list[StoredTask]:
    """Give each parsed task an id and created_at, append it, return the stored ones."""
    with _lock:
        stored = _read()
        added = [
            StoredTask(
                id=uuid4().hex,
                created_at=datetime.now(timezone.utc),
                **task.model_dump(),
            )
            for task in tasks
        ]
        _write(stored + added)
        return added


def delete_task(task_id: str) -> bool:
    """Remove the task with this id. Returns False when no task has that id."""
    with _lock:
        stored = _read()
        remaining = [task for task in stored if task.id != task_id]
        if len(remaining) == len(stored):
            return False
        _write(remaining)
        return True
