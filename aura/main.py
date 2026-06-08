"""Aura FastAPI application entrypoint.

Run with:  uvicorn aura.main:app --reload
Then open:  http://127.0.0.1:8000
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from aura.api import dashboard, integrations_routes
from aura.wellbeing import store

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    store.init_db()
    yield


app = FastAPI(
    title="Aura — Emotional Well-being Companion for Software Professionals",
    version="0.1.0",
    description="Reads the emotional weather of an engineer's workday and helps them "
                "stay well — across chat, email, calendar, code review, and the terminal.",
    lifespan=lifespan,
)


# --- API routers ---
app.include_router(dashboard.router)
app.include_router(integrations_routes.router)

# --- Demo controls ---
demo_router = APIRouter(prefix="/api/demo", tags=["demo"])


@demo_router.post("/seed")
def seed_demo() -> dict:
    """Seed the 'Week in the Life of Maya' narrative dataset."""
    from aura.demo.story import seed_story

    return seed_story()


@demo_router.post("/reset")
def reset_demo() -> dict:
    store.reset()
    return {"status": "reset"}


app.include_router(demo_router)


# --- Static dashboard ---
if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(str(WEB_DIR / "index.html"))
