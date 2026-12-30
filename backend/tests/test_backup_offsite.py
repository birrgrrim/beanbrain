"""Encrypted copies of backups, and the job that carries them away."""

import os
import sqlite3
import subprocess
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pyrage
import pytest

from app import backup
from app.backup import backup_database, backup_status, encrypt_newest
from app.restore import check_backup, decrypt_backup

COPY = Path(__file__).parents[2] / "deploy" / "offsite-copy.sh"
NOW = datetime(2026, 3, 10, 12, tzinfo=timezone.utc)


@pytest.fixture
def home(tmp_path):
    with closing(sqlite3.connect(tmp_path / "beanbrain.db")) as db:
        db.execute("CREATE TABLE coffees (name)")
        db.execute("INSERT INTO coffees VALUES ('Las Botijas')")
        db.commit()
    return tmp_path


@pytest.fixture
def secret(home):
    identity = pyrage.x25519.Identity.generate()
    (home / "key.pub").write_text(f"{identity.to_public()}\n")
    return str(identity)


def back_up(home, now=NOW):
    backup_database(home / "beanbrain.db", home / "backups", 7, now)
    return encrypt_newest(home / "backups", home / "offsite", home / "key.pub")


def carry(home):
    subprocess.run(["/bin/bash", COPY, home / "offsite", home / "cloud"], check=True)


def status(home, now=NOW):
    return backup_status(home / "backups", home / "offsite", home / "key.pub", now)


def test_nothing_is_encrypted_without_a_key(home):
    assert back_up(home) is None
    assert not (home / "offsite").exists()
    assert not status(home).offsite_expected
    assert not status(home).stale


def test_copy_opens_only_with_the_secret_key(home, secret):
    made = back_up(home)
    assert b"SQLite" not in made.read_bytes()
    assert encrypt_newest(home / "backups", home / "offsite", home / "key.pub") is None  # Already done.

    decrypt_backup(made, secret, home / "opened.db")
    check_backup(home / "opened.db")
    with pytest.raises(ValueError, match="Cannot decrypt"):
        decrypt_backup(made, str(pyrage.x25519.Identity.generate()), home / "other.db")


@pytest.mark.skipif(os.name != "posix", reason="a shell script")
def test_copies_are_carried_away_and_thinned_out(home, secret, monkeypatch):
    monkeypatch.setattr(backup, "KEEP_NEWEST", 7)
    for day in range(9):
        back_up(home, NOW + timedelta(days=day))
        carry(home)
    copies = {path.name for path in (home / "cloud").iterdir()}
    assert copies == {path.name for path in (home / "offsite").glob("*.age")}
    assert len(copies) == 8  # The newest 7, and the first of the month.

    # A server that lost its files must not take the copies with it.
    for path in sorted((home / "offsite").glob("*.age"))[1:]:
        path.unlink()
    carry(home)
    assert len(list((home / "cloud").iterdir())) == 8


@pytest.mark.skipif(os.name != "posix", reason="a shell script")
def test_warns_when_copies_stop(home, secret):
    back_up(home)
    assert status(home).stale  # Nothing has left the machine yet.
    carry(home)
    assert status(home).last_offsite == NOW
    assert not status(home).stale
    assert status(home, NOW + timedelta(hours=49)).stale
