"""Consistent copies of the live database, made daily and before migrations."""

import asyncio
import logging
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .config import BACKUP_DIR, DATABASE_PATH

logger = logging.getLogger(__name__)

KEEP_NEWEST = 30
CHECK_INTERVAL = 30 * 60  # seconds
_NAME = re.compile(r"^beanbrain-.+-m\d{3}-(\d{8}T\d{12})Z\.db$")


def backup_database(database_path: Path, backup_dir: Path, migration: int, now: datetime | None = None) -> Path:
    """Copy with SQLite's backup API: unlike `cp`, it is safe while the app is writing."""
    now = now or datetime.now(timezone.utc)
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / f"beanbrain-{__version__}-m{migration:03d}-{now:%Y%m%dT%H%M%S%f}Z.db"
    partial = target.with_suffix(".partial")
    partial.unlink(missing_ok=True)
    with closing(sqlite3.connect(database_path)) as source, closing(sqlite3.connect(partial)) as copy:
        source.backup(copy)
    # Only a finished copy gets the final name.
    return partial.rename(target)


def back_up_if_due(database_path: Path, backup_dir: Path, migration: int, now: datetime | None = None) -> Path | None:
    """Make the backup of the day, unless there is one already."""
    now = now or datetime.now(timezone.utc)
    last = max(_list(backup_dir).values(), default=None)
    if last is not None and last.astimezone().date() >= now.astimezone().date():
        return None
    made = backup_database(database_path, backup_dir, migration, now)
    logger.info("Backed up the database to %s", made)
    prune(backup_dir)
    return made


def prune(backup_dir: Path) -> None:
    """Keep the newest backups and the first one of every month.

    Counted, not dated: after a long pause every backup is old, and none may be lost for that.
    """
    backups = sorted(_list(backup_dir).items(), key=lambda item: item[1])
    months = set()
    for path, made in backups[:-KEEP_NEWEST]:
        month = (made.year, made.month)
        if month in months:
            path.unlink()
        months.add(month)


async def keep_backed_up(database_path: Path, backup_dir: Path, migration: int) -> None:
    """Catch up at startup, then make one backup a day."""
    while True:
        try:
            await asyncio.to_thread(back_up_if_due, database_path, backup_dir, migration)
        except Exception:
            logger.exception("Backup failed, trying again later")
        await asyncio.sleep(CHECK_INTERVAL)


def _list(backup_dir: Path) -> dict[Path, datetime]:
    """Backups made here. Files with other names are never touched."""
    found = {}
    for path in backup_dir.iterdir() if backup_dir.is_dir() else []:
        if match := _NAME.match(path.name):
            found[path] = datetime.strptime(match[1], "%Y%m%dT%H%M%S%f").replace(tzinfo=timezone.utc)
    return found


def main() -> None:
    """Make a backup now: `python -m app.backup`."""
    # Imported here, because migrations make backups too.
    from .migrate import current_migration

    print(backup_database(DATABASE_PATH, BACKUP_DIR, current_migration(DATABASE_PATH)))


if __name__ == "__main__":
    main()
