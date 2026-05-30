import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from backend.database import Base, SessionLocal, engine, init_db
from backend.routers import agents, messages, workflows, ws
from backend.services.channel_service import telegram_service
from backend.services.model_migration import migrate_decommissioned_models
from backend.services.template_seeder import seed_templates
from backend.tools import TOOL_REGISTRY

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with engine.connect() as conn:
        conn.execute(text("PRAGMA journal_mode=WAL"))
        conn.commit()

    db = SessionLocal()
    try:
        n = migrate_decommissioned_models(db)
        if n:
            logging.info("Upgraded %s agent(s) to model %s", n, os.getenv("DEFAULT_MODEL", "openai/gpt-oss-120b"))
        seed_templates(db)
    finally:
        db.close()

    telegram_task = asyncio.create_task(telegram_service.start())
    yield
    telegram_task.cancel()
    try:
        await telegram_task
    except asyncio.CancelledError:
        pass
    await telegram_service.stop()


app = FastAPI(
    title="AI Agent Orchestration Platform",
    version="0.2.0",
    lifespan=lifespan,
)

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents.router)
app.include_router(workflows.router)
app.include_router(messages.router)
app.include_router(ws.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/tools")
def list_tools():
    return list(TOOL_REGISTRY.keys())
