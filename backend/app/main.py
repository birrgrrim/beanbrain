import asyncio
import logging
import os
from contextlib import asynccontextmanager, suppress

from fastapi import APIRouter, FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.routing import Route

from . import __version__
from .backup import BackupStatus, backup_status, keep_backed_up
from .config import AVATAR_DIR, BACKUP_DIR, BACKUP_KEY_PATH, DATA_DIR, DATABASE_PATH, FRONTEND_DIR, OFFSITE_DIR
from .database import SessionLocal
from .mcp_server import handle_mcp, running_mcp
from .migrate import upgrade_database
from .routers import (
    avatars,
    brew_setups,
    coffees,
    descriptors,
    grinder_settings,
    grinders,
    origins,
    reviews,
    roasteries,
    scrape,
    tasters,
)
from .seed import seed_database, seed_descriptor_names, seed_origins
from .spa import SpaStaticFiles

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.environ.get("TESTING"):
        async with running_mcp(app):
            yield
        return

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logger.info("Starting BeanBrain %s with data in %s", __version__, DATA_DIR)
    migration = upgrade_database(DATABASE_PATH, BACKUP_DIR)
    with SessionLocal() as db:
        seed_database(db)
        seed_origins(db)
        seed_descriptor_names(db)

    backups = asyncio.create_task(keep_backed_up(DATABASE_PATH, BACKUP_DIR, migration))
    async with running_mcp(app):
        yield
    backups.cancel()
    with suppress(asyncio.CancelledError):
        await backups


app = FastAPI(
    title="BeanBrain",
    version=__version__,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)

api = APIRouter(prefix="/api")
for module in (
    coffees,
    reviews,
    grinder_settings,
    descriptors,
    grinders,
    brew_setups,
    origins,
    roasteries,
    tasters,
    scrape,
    avatars,
):
    api.include_router(module.router)


@api.get("/health")
def health():
    return {"status": "ok", "version": __version__}


@api.get("/backups")
def backups() -> BackupStatus:
    return backup_status(BACKUP_DIR, OFFSITE_DIR, BACKUP_KEY_PATH)


app.include_router(api)
# Not a mount, which would match only "/mcp/".
app.router.routes.append(Route("/mcp", handle_mcp))
AVATAR_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/avatars", StaticFiles(directory=AVATAR_DIR), name="avatars")
app.mount("/", SpaStaticFiles(directory=FRONTEND_DIR, html=True, check_dir=False), name="frontend")
