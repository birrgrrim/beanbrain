"""Where things are. Everything that must survive an update lives in the data directory."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = Path(os.environ.get("BEANBRAIN_DATA_DIR", ROOT / "data")).resolve()
FRONTEND_DIR = Path(os.environ.get("BEANBRAIN_FRONTEND_DIR", ROOT / "frontend" / "build")).resolve()

DATABASE_PATH = DATA_DIR / "beanbrain.db"
BACKUP_DIR = DATA_DIR / "backups"
# The public key that copies for elsewhere are encrypted for. Without it none are made.
BACKUP_KEY_PATH = DATA_DIR / "backup-key.pub"
# Where these copies wait to be carried off the machine.
OFFSITE_DIR = Path(os.environ.get("BEANBRAIN_OFFSITE_DIR", DATA_DIR / "offsite")).resolve()
AVATAR_DIR = DATA_DIR / "avatars"
IMAGE_DIR = DATA_DIR / "images"
