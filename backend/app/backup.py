"""Consistent copies of the live database: daily, before migrations, and encrypted for elsewhere."""

import asyncio
import logging
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pyrage

from . import __version__
from .config import BACKUP_DIR, BACKUP_KEY_PATH, DATABASE_PATH, OFFSITE_DIR

logger = logging.getLogger(__name__)

KEEP_NEWEST = 30
CHECK_INTERVAL = 30 * 60  # seconds
_NAME = re.compile(r"^beanbrain-.+-m\d{3}-(\d{8}T\d{12})Z\.db(\.age)?$")
WARN_AFTER = timedelta(hours=48)
# Written by the job that carries the copies away: the name of the newest one it copied.
COPIED_MARKER = ".copied"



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


def encrypt_newest(backup_dir: Path, offsite_dir: Path, key_path: Path) -> Path | None:
    """Prepare the newest backup for a place that others may read, unless that is done."""
    backups = _list(backup_dir)
    if not key_path.exists() or not backups:
        return None
    newest = max(backups, key=lambda path: backups[path])
    target = offsite_dir / f"{newest.name}.age"
    if target.exists():
        return None
    offsite_dir.mkdir(parents=True, exist_ok=True)
    key = pyrage.x25519.Recipient.from_str(key_path.read_text().strip())
    partial = target.with_suffix(".partial")
    partial.write_bytes(pyrage.encrypt(newest.read_bytes(), [key]))
    # The job that carries it away runs as another user.
    partial.chmod(0o644)
    partial.rename(target)
    prune(offsite_dir)
    return target


@dataclass(frozen=True)
class BackupStatus:
    last: datetime | None
    # The newest copy known to have left the machine.
    last_offsite: datetime | None
    offsite_expected: bool
    stale: bool


def backup_status(backup_dir: Path, offsite_dir: Path, key_path: Path, now: datetime | None = None) -> BackupStatus:
    now = now or datetime.now(timezone.utc)
    last = max(_list(backup_dir).values(), default=None)
    marker = offsite_dir / COPIED_MARKER
    last_offsite = _made_at(marker.read_text().strip()) if marker.exists() else None
    expected = [last, last_offsite] if key_path.exists() else [last]
    stale = any(made is None or now - made > WARN_AFTER for made in expected)
    return BackupStatus(last, last_offsite, key_path.exists(), stale)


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
            await asyncio.to_thread(encrypt_newest, backup_dir, OFFSITE_DIR, BACKUP_KEY_PATH)
        except Exception:
            logger.exception("Backup failed, trying again later")
        await asyncio.sleep(CHECK_INTERVAL)


def _list(backup_dir: Path) -> dict[Path, datetime]:
    """Backups made here. Files with other names are never touched."""
    found = {}
    for path in backup_dir.iterdir() if backup_dir.is_dir() else []:
        if made := _made_at(path.name):
            found[path] = made
    return found


def _made_at(name: str) -> datetime | None:
    match = _NAME.match(name)
    return match and datetime.strptime(match[1], "%Y%m%dT%H%M%S%f").replace(tzinfo=timezone.utc)


def main() -> None:
    """Make a backup now: `python -m app.backup`."""
    # Imported here, because migrations make backups too.
    from .migrate import current_migration

    print(backup_database(DATABASE_PATH, BACKUP_DIR, current_migration(DATABASE_PATH)))


if __name__ == "__main__":
    main()
