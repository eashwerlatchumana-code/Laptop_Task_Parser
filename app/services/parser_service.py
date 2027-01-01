"""Turn free text into a list of tasks using the local LM Studio model.

The model gets no context: only a fixed system prompt and the user's text.
It returns JSON that must match the TaskList schema; anything that does not
validate is rejected before the caller sees it.

Public API: parse_text() and call_model(). Everything prefixed with an
underscore is a private helper, used only inside this module.
"""

import requests
from pydantic import ValidationError

from app.config import (
    LMSTUDIO_BASE_URL,
    MODEL_KEY,
    REQUEST_TIMEOUT_SECONDS,
    TEMPERATURE,
)
from app.errors import (
    EmptyTextError,
    InvalidReplyError,
    ModelNotLoadedError,
    ModelResponseError,
    ModelTimeoutError,
    ModelUnreachableError,
)
from app.schemas.task import Task, TaskList
from app.services.model_service import is_model_loaded

CHAT_URL = f"{LMSTUDIO_BASE_URL}/v1/chat/completions"
MAX_TOKENS = 500

SYSTEM_PROMPT = (
    "You extract tasks from the user's text.\n\n"
    "Return JSON only, in this shape:\n"
    '{"tasks": [{"name": "...", "duration_min": 0, "category": "...", "bucket": "..."}]}\n\n'
    "Rules:\n"
    "- One entry per distinct task. Never invent a task the user did not mention.\n"
    '- name: a short phrase for the task, e.g. "Write report".\n'
    '- duration_min: whole minutes from what the user said. "an hour" is 60, '
    '"half an hour" is 30. If the user did not give a time, use null. '
    "Never estimate a duration.\n"
    "- category: one of work, study, coding, ai_learning, personal, admin, other, "
    "unknown. Use unknown when you cannot tell which category the task belongs to.\n"
    '- bucket: "current" if the task is part of today\'s main plan; '
    '"sidequest" if it is optional, a detour, or something that just popped into the user\'s head.\n'
    "- The user writes in English. Always return at least one task."
)


def _task_list_schema() -> dict:
    """Private helper: return the TaskList JSON schema with every $ref inlined.

    Pydantic puts the nested Task model under "$defs" and points at it with
    "$ref". LM Studio's structured-output engine has had trouble with $ref
    (lmstudio-bug-tracker issues #173 and #551), so we inline it here.
    """
    schema = TaskList.model_json_schema()
    defs = schema.pop("$defs", {})

    def inline(node):
        if isinstance(node, dict):
            ref = node.get("$ref")
            if ref is not None:
                return inline(defs[ref.rsplit("/", 1)[-1]])
            return {key: inline(value) for key, value in node.items()}
        if isinstance(node, list):
            return [inline(item) for item in node]
        return node

    return inline(schema)


TASK_LIST_SCHEMA = _task_list_schema()


def _build_payload(text: str) -> dict:
    """Private helper: the chat-completions body sent to LM Studio."""
    return {
        "model": MODEL_KEY,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "stream": False,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "task_list",
                "strict": True,
                "schema": TASK_LIST_SCHEMA,
            },
        },
    }


def call_model(text: str) -> str:
    """Send the text to the model and return the raw JSON reply string."""
    try:
        response = requests.post(
            CHAT_URL, json=_build_payload(text), timeout=REQUEST_TIMEOUT_SECONDS
        )
        response.raise_for_status()
    except requests.exceptions.ConnectionError as error:
        raise ModelUnreachableError(
            "Can't reach LM Studio. Is the server running?"
        ) from error
    except requests.exceptions.Timeout as error:
        raise ModelTimeoutError("The model took too long to respond.") from error
    except requests.exceptions.HTTPError as error:
        raise ModelResponseError(
            f"LM Studio returned an error: {error.response.status_code} {error.response.text}"
        ) from error

    try:
        choice = response.json()["choices"][0]
        content = choice["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as error:
        raise ModelResponseError("The reply wasn't in the expected format.") from error

    if choice.get("finish_reason") != "stop":
        raise ModelResponseError(
            f"The model stopped early (finish_reason: {choice.get('finish_reason')})."
        )
    if not isinstance(content, str) or not content.strip():
        raise ModelResponseError("The model returned an empty reply.")

    return content


def _validate(reply: str) -> list[Task]:
    """Private helper: validate the model's JSON reply, naming the fields that were wrong."""
    try:
        return TaskList.model_validate_json(reply).tasks
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in problem['loc'])}: {problem['msg']}"
            for problem in error.errors()
        )
        raise InvalidReplyError(f"Model reply failed validation: {problems}") from error


def _drop_unknown_categories(tasks: list[Task]) -> list[Task]:
    """Private helper: drop tasks whose category the model could not tell."""
    return [task for task in tasks if task.category != "unknown"]


def apply_bucket_rule(tasks: list[Task], has_current: bool) -> list[Task]:
    """Promote sidequests to current when the Current list is still empty.

    The model decides the bucket from the wording. This only promotes:
    when Current has no task yet (has_current=False), every sidequest the
    model returned becomes current. When a current task already exists the
    model's buckets are left as they are.
    """
    if has_current:
        return tasks
    return [
        task.model_copy(update={"bucket": "current"})
        if task.bucket == "sidequest"
        else task
        for task in tasks
    ]


def parse_text(text: str, has_current: bool = False) -> list[Task]:
    """Turn the user's text into validated tasks.

    Raises EmptyTextError, ModelNotLoadedError, ModelUnreachableError,
    ModelTimeoutError, ModelResponseError or InvalidReplyError.
    """
    if not text or not text.strip():
        raise EmptyTextError("The text is empty.")

    try:
        loaded = is_model_loaded()
    except RuntimeError as error:
        # model_service raises RuntimeError when the server is not running.
        raise ModelUnreachableError(str(error)) from error
    if not loaded:
        raise ModelNotLoadedError("The model is not loaded. Load it first.")

    reply = call_model(text.strip())
    tasks = _drop_unknown_categories(_validate(reply))
    return apply_bucket_rule(tasks, has_current)
