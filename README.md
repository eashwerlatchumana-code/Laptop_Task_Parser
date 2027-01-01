# Laptop Task Parser

Type what is on your mind; a small model running in LM Studio on your own
machine splits the text into tasks, each with a name, a duration in minutes,
a category, and a bucket — **current** (part of today's main plan) or
**sidequest** (optional detours). Nothing leaves the machine.

## Layout

```
app/
  main.py                  FastAPI app, CORS, routers
  config.py                reads .env: LM_URL, MODEL_KEY
  errors.py                exception types the router maps to HTTP statuses
  schemas/task.py          Task, TaskList and StoredTask pydantic models
  services/model_service.py  start, load, unload and check the LM Studio model
  services/parser_service.py  text -> tasks (prompt, JSON schema, validation)
  services/task_store.py   data/tasks.json: list, add, delete
  routers/parse.py         POST /api/parse
  routers/tasks.py         GET /api/tasks, DELETE /api/tasks/{id}
  routers/model.py         GET /api/model/status, POST /api/model/load, /unload
tests/
  test_model_load.py       smoke script for loading and unloading the model
```

## Setup

1. Install Python 3.12 or newer.
2. Install the dependencies: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and fill in `LM_URL` and `MODEL_KEY`.
4. Start LM Studio's server and load the model (or use `POST /api/model/load`).

## Run

```
uvicorn app.main:app --reload --port 8000
```

## Endpoints

| Method | Path                | Body                                | Returns                                   |
| ------ | ------------------- | ----------------------------------- | ----------------------------------------- |
| GET    | `/`                 | —                                   | `{"status": "ok"}`                        |
| GET    | `/api/model/status` | —                                   | `{"server_running": bool, "loaded": bool}` |
| POST   | `/api/model/load`   | —                                   | `{"loaded": true}`                        |
| POST   | `/api/model/unload` | —                                   | `{"loaded": false}`                       |
| POST   | `/api/parse`        | `{"text": "..."}`                    | `{"tasks": [{"id", "name", "duration_min", "category", "bucket", "created_at"}]}` |
| GET    | `/api/tasks`        | —                                   | `{"tasks": [...]}` — every saved task   |
| DELETE | `/api/tasks/{id}`   | —                                   | `204`, or `404` when no task has that id |

`POST /api/parse` saves the tasks it returns into `data/tasks.json` and gives
each one an `id` (used by `DELETE`) and a `created_at`. `GET /api/tasks`
returns the whole file, oldest first; the frontend splits them by `bucket`.
History is kept forever — delete the file to clear it.

The model decides the `bucket` from the wording and that is final — the app
never moves a task between `current` and `sidequest`.

A task's `category` is one of `work`, `study`, `coding`, `ai_learning`,
`personal`, `admin`, `other`, or `unknown` — the last when the model cannot
tell. Tasks with category `unknown` are dropped before the reply is returned,
so the response may be `{"tasks": []}`. `duration_min` is null when the user
did not give a time; the model never estimates one.

### Errors from `/api/parse`

- `422` — the text is blank.
- `503` — the model is not loaded, or LM Studio is not running.
- `504` — the model did not answer in time.
- `502` — the model's reply was not valid JSON for the task schema.

## Widget (Electron)

`widget/` holds the desktop widget: a frameless, transparent Electron window
that sits above the desktop and below every app, and starts at login.

```
cd widget
npm install
npm start
```

- `main.js` — the window, the bottom-of-z-order nudge (koffi + Win32
  `SetWindowPos`, because a window reparented into the desktop WorkerW layer
  cannot receive clicks), the IPC handlers that call the backend with
  `net.fetch`, autostart.
- `preload.js` — exposes `window.widget` to the renderer.
- `index.html`, `styles.css`, `renderer.js` — the Figma frame "Sidequest
  desktop task widget": tabs, task cards with an X, the model toggle and chip,
  the text box, and the error strip that grows the window.
- `assets/` — the two icons exported from Figma.

The widget calls the backend at `http://localhost:8000`; set `WIDGET_API_BASE`
to point it elsewhere. It uses no CORS because requests go through the main
process. Fonts fall back to Segoe UI / Consolas until Space Grotesk, Instrument
Sans and Nimbus Mono PS are installed on the machine.

## Run the backend at login

`scripts/start-backend.vbs` starts `uvicorn app.main:app --port 8000` with no
console window, using the project's `.venv` (falls back to `pythonw` on PATH).

To start it with Windows, run the installer once from the repo root:

```
powershell -ExecutionPolicy Bypass -File scripts\install-backend-autostart.ps1
```

It puts a shortcut to `scripts/start-backend.vbs` in the Startup folder
(`shell:startup`), so the backend runs on every sign-in. Add `-Remove` to take
the shortcut out again. The widget's own startup entry brings up the widget.

LM Studio's server still has to be running for the model to load — start it
from LM Studio, or add `lms server start` the same way.
