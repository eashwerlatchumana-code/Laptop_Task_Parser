"""FastAPI application for the Laptop Task Parser backend."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import model, parse, tasks

app = FastAPI(title="Laptop Task Parser")

# The desktop frontend runs on localhost at a port it picks itself.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(parse.router)
app.include_router(tasks.router)
app.include_router(model.router)


@app.get("/")
def health() -> dict[str, str]:
    """Health check."""
    return {"status": "ok"}
