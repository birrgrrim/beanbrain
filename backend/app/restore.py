"""Replaces the database with a backup. Run with `python -m app.restore FILE`.

Stop the server first. The current data is backed up before it is replaced.
"""

import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from .backup import backup_database
from .config import BACKUP_DIR, DATABASE_PATH
from .migrate import current_migration


def restore_database(source_path: Path, database_path: Path, backup_dir: Path) -> Path | None:
    """Returns the backup made of the data that was replaced."""
    check_backup(source_path)
    replaced = None
    if database_path.exists() and database_path.stat().st_size > 0:
        replaced = backup_database(database_path, backup_dir, current_migration(database_path))
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(source_path)) as source, closing(sqlite3.connect(database_path)) as target:
        source.backup(target)
    # Otherwise the newest backup would hold the data that was just replaced.
    backup_database(database_path, backup_dir, current_migration(database_path))
    return replaced


def check_backup(path: Path) -> None:
    try:
        with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as db:
            [result] = db.execute("PRAGMA integrity_check").fetchone()
            db.execute("SELECT count(*) FROM coffees")
    except sqlite3.Error as error:
        raise ValueError(f"{path} is not a BeanBrain backup: {error}") from error
    if result != "ok":
        raise ValueError(f"{path} is damaged: {result}")


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m app.restore FILE")
    try:
        replaced = restore_database(Path(sys.argv[1]), DATABASE_PATH, BACKUP_DIR)
    except (ValueError, OSError) as error:
        sys.exit(str(error))
    print("Restored." + (f" The previous data is in {replaced}" if replaced else ""))


if __name__ == "__main__":
    main()
