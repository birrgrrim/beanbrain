import asyncio
import logging
import os
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .backup import backup_dir_for, keep_backed_up
from .database import SessionLocal, engine
from .migrate import upgrade_database
from fastapi.staticfiles import StaticFiles

from .routers import coffees, descriptors, reviews, grinder_settings, tasters, scrape, grinders, brew_setups, origins, roasteries, avatars
from .seed import seed_database, seed_origins


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.environ.get("TESTING"):
        yield
        return

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    database_path = Path(engine.url.database).resolve()
    backup_dir = backup_dir_for(database_path)
    migration = upgrade_database(database_path, backup_dir)
    with SessionLocal() as db:
        seed_database(db)
        seed_origins(db)

    backups = asyncio.create_task(keep_backed_up(database_path, backup_dir, migration))
    yield
    backups.cancel()
    with suppress(asyncio.CancelledError):
        await backups


app = FastAPI(title="BeanBrain", version=__version__, lifespan=lifespan)

cors_origins = os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://localhost:5174").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(coffees.router)
app.include_router(reviews.router)
app.include_router(grinder_settings.router)
app.include_router(descriptors.router)
app.include_router(grinders.router)
app.include_router(brew_setups.router)
app.include_router(origins.router)
app.include_router(roasteries.router)
app.include_router(tasters.router)
app.include_router(scrape.router)
app.include_router(avatars.router)

# Serve uploaded avatars
_avatar_dir = os.path.join(os.path.dirname(__file__), "..", "avatars")
os.makedirs(_avatar_dir, exist_ok=True)
app.mount("/avatars", StaticFiles(directory=_avatar_dir), name="avatars")


@app.get("/health")
def health():
    return {"status": "ok"}
