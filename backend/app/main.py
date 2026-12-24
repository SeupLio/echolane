from __future__ import annotations

import asyncio
import logging
import random
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes_chat import router as chat_router
from app.api.routes_game import router as game_router
from app.api.routes_world import router as world_router
from app.api.ws_hub import ws_hub
from app.api.ws_routes import router as ws_router
from app.config import BASE_DIR, settings
from app.db.database import create_tables, get_session_maker, init_engine
from app.db.seed_world import seed_world_if_empty
from app.services.ripple_service import trigger_npc_encounter

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("echolane")


async def _background_sim_loop() -> None:
    """Gentle autonomous neighborhood heartbeat when at least 1 player is online."""
    pairs = [
        ("npc_linyi", "npc_azhe", "cafe"),
        ("npc_laozhou", "npc_xiaoman", "tavern"),
        ("npc_linyi", "npc_laozhou", "shop"),
        ("npc_azhe", "npc_xiaoman", "cafe"),
    ]
    while True:
        await asyncio.sleep(max(20, settings.auto_sim_interval_seconds))
        if not ws_hub.online_player_ids():
            continue
        try:
            a, b, loc = random.choice(pairs)
            async with get_session_maker()() as session:
                await trigger_npc_encounter(session, a, b, loc)
        except Exception as exc:
            logger.warning("Background sim tick skipped: %s", exc)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_engine()
    await create_tables()
    async with get_session_maker()() as session:
        await seed_world_if_empty(session)
    logger.info(
        "EchoLane backend ready | LLM_MODE=%s | DB=%s",
        settings.llm_mode,
        settings.database_path,
    )
    sim_task = None
    if settings.auto_sim_interval_seconds > 0:
        sim_task = asyncio.create_task(_background_sim_loop())
    try:
        yield
    finally:
        if sim_task:
            sim_task.cancel()


app = FastAPI(
    title="EchoLane (回声里) API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(world_router)
app.include_router(chat_router)
app.include_router(game_router)
app.include_router(ws_router)

# Optional single-port serving when frontend/dist has been built
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
