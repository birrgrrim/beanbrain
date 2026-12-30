import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

import pytest
from alembic import command

from app import backup, migrate
from app.backup import back_up_if_due, backup_database
from app.migrate import alembic_config, current_revision, upgrade_database
from app.restore import restore_database

NOON = datetime(2026, 3, 10, 12, tzinfo=timezone.utc)


@pytest.fixture()
def paths(tmp_path):
    return tmp_path / "beanbrain.db", tmp_path / "backups"


def run(database, sql):
    with closing(sqlite3.connect(database)) as db, db:
        return db.execute(sql).fetchall()


def test_empty_database_gets_the_schema_of_the_models(paths):
    database, backups = paths
    assert upgrade_database(database, backups) == 8
    command.check(alembic_config(database))  # Raises if the models differ.
    assert not backups.exists()  # There was nothing to back up.


def test_database_older_than_alembic_is_kept(paths):
    database, backups = paths
    command.upgrade(alembic_config(database), "3817fe24fdf7")
    run(database, "INSERT INTO tasters (name) VALUES ('Demo')")
    run(database, "DROP TABLE alembic_version")
    upgrade_database(database, backups)
    assert run(database, "SELECT name, avatar FROM tasters") == [("Demo", None)]


def test_data_is_backed_up_before_a_migration_and_kept(paths):
    database, backups = paths
    command.upgrade(alembic_config(database), "3817fe24fdf7")
    for sql in (
        "INSERT INTO roasteries (id, name) VALUES (1, 'R')",
        "INSERT INTO coffees (id, name, roastery_id) VALUES (1, 'C', 1)",
        "INSERT INTO tasters (id, name) VALUES (1, 'T')",
        "INSERT INTO brew_setups (id, method_type, name) VALUES (1, 'moka', 'M')",
        "INSERT INTO reviews (coffee_id, taster_id, rating) VALUES (1, 1, 8)",
    ):
        run(database, sql)
    upgrade_database(database, backups)
    assert run(database, "SELECT rating, brew_setup_id FROM reviews") == [(8, 1)]

    [made] = backups.iterdir()
    assert "-m001-" in made.name
    assert current_revision(made) == "3817fe24fdf7"
    assert run(made, "SELECT rating FROM reviews") == [(8,)]

    upgrade_database(database, backups)  # Up to date, so nothing happens.
    assert len(list(backups.iterdir())) == 1


def test_failed_backup_stops_the_migration(paths, monkeypatch):
    database, backups = paths
    command.upgrade(alembic_config(database), "3817fe24fdf7")

    def fail(*args):
        raise OSError("disk full")

    monkeypatch.setattr(migrate, "backup_database", fail)
    with pytest.raises(OSError):
        upgrade_database(database, backups)
    assert current_revision(database) == "3817fe24fdf7"


def test_one_backup_a_day(paths):
    database, backups = paths
    upgrade_database(database, backups)
    assert back_up_if_due(database, backups, 6, NOON)
    assert back_up_if_due(database, backups, 6, NOON) is None
    assert back_up_if_due(database, backups, 6, NOON + timedelta(days=1))


def test_old_backups_survive_a_long_pause(paths, monkeypatch):
    database, backups = paths
    monkeypatch.setattr(backup, "KEEP_NEWEST", 3)
    upgrade_database(database, backups)
    backups.mkdir()
    foreign = backups / "beanbrain-2026-03-01.db"
    foreign.write_text("made by hand")
    for day in range(5):
        backup_database(database, backups, 6, NOON + timedelta(days=day))
    back_up_if_due(database, backups, 6, NOON + timedelta(days=300))
    days = [path.name.split("-")[3][:8] for path in sorted(backups.glob("*-m006-*"))]
    # The first of the month, then the three newest, however old.
    assert days == ["20260310", "20260313", "20260314", "20270104"]
    assert foreign.exists()



def test_restore_keeps_what_it_replaces(paths, tmp_path):
    database, backups = paths
    upgrade_database(database, backups)
    run(database, "INSERT INTO tasters (name) VALUES ('Before')")
    made = backup_database(database, tmp_path / "copies", 6)
    run(database, "UPDATE tasters SET name = 'After'")

    replaced = restore_database(made, database, backups)
    assert run(database, "SELECT name FROM tasters") == [("Before",)]
    assert run(replaced, "SELECT name FROM tasters") == [("After",)]
    assert run(max(backups.iterdir()), "SELECT name FROM tasters") == [("Before",)]


def test_restore_refuses_other_files(paths, tmp_path):
    database, backups = paths
    upgrade_database(database, backups)
    other = tmp_path / "other.db"
    run(other, "CREATE TABLE something (id INTEGER)")
    with pytest.raises(ValueError, match="not a BeanBrain backup"):
        restore_database(other, database, backups)
    assert not backups.exists()
