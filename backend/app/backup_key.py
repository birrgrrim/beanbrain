"""Creates the key for copies of backups kept elsewhere. Run with `python -m app.backup_key`.

Only the public half is saved, so a stolen machine or copy cannot open them.
"""

import sys

import pyrage

from .config import BACKUP_KEY_PATH


def main() -> None:
    if BACKUP_KEY_PATH.exists():
        sys.exit(f"{BACKUP_KEY_PATH} already exists. Remove it first to start using a new key")
    identity = pyrage.x25519.Identity.generate()
    print("Secret key. Save it in a password manager now: it is not stored and not shown again.")
    print(f"\n{identity}\n")
    BACKUP_KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
    BACKUP_KEY_PATH.write_text(f"{identity.to_public()}\n")
    print("New backups will be encrypted for this key.")


if __name__ == "__main__":
    main()
