"""Applies schema migrations, backing up existing data first."""

import logging
import sqlite3
from contextlib import closing
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

from .backup import backup_database

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent


def alembic_config(database_path: Path) -> Config:
    config = Config(BACKEND_DIR / "alembic.ini")
    # Read by migrations/env.py, which then leaves the logging of the app alone.
    config.attributes["database_url"] = f"sqlite:///{database_path}"
    return config


def current_revision(database_path: Path) -> str | None:
    with closing(sqlite3.connect(database_path)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'alembic_version'").fetchone():
            return None
        row = db.execute("SELECT version_num FROM alembic_version").fetchone()
        return row[0] if row else None


def migration_number(config: Config, revision: str | None) -> int:
    """How many migrations lead to this revision."""
    if revision is None:
        return 0
    return len(list(ScriptDirectory.from_config(config).iterate_revisions(revision, "base")))


def current_migration(database_path: Path) -> int:
    return migration_number(alembic_config(database_path), current_revision(database_path))


def upgrade_database(database_path: Path, backup_dir: Path) -> int:
    """Bring the schema up to date. Returns the number of the last migration."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    has_data = database_path.exists() and database_path.stat().st_size > 0
    config = alembic_config(database_path)
    head = ScriptDirectory.from_config(config).get_current_head()
    current = current_revision(database_path) if has_data else None

    if current != head:
        if has_data:
            made = backup_database(database_path, backup_dir, migration_number(config, current))
            logger.info("Backed up the database to %s", made)
        logger.info("Migrating the database from %s to %s", current, head)
        command.upgrade(config, "head")
    return migration_number(config, head)
