# Deployment

BeanBrain runs on a Mac as one launchd daemon under a service user without a login, behind Caddy. The scripts are in `deploy/`.

```
/Users/services/beanbrain/
├── current -> releases/<name>
├── releases/       # code, built UI and a Python environment for each release
├── data/           # database, backups and uploaded avatars
├── python/         # Python managed by uv
└── logs/
```

## Requirements

- A user `services` in the group `staff`
- `uv` and `caddy` from Homebrew
- SSH access as an administrator

## Installing and updating

On the development machine, with everything committed:

```bash
make deploy HOST=server
```

The script makes a backup first. If the new release does not become healthy within a minute, it goes back to the previous one. If the release had already changed the schema, it also restores the backup made just before that.

The server listens on `127.0.0.1:8001`. For a new installation, add a site to Caddy:

```
beanbrain.example {
	reverse_proxy 127.0.0.1:8001
}
```

## Moving from version 0.3

Version 0.3 had separate daemons for the backend, frontend and backups. Install the new release beside it, then let it take over:

```bash
make deploy HOST=server
ssh -t server sudo /Users/services/beanbrain/current/deploy/take-over.sh
```

It copies the data, compares what both versions answer, switches the site in Caddy, and retires the old daemons. If anything fails, the old version comes back. Restarting Caddy interrupts the other sites for a moment.

The old files stay in `backend/`, `frontend/`, `deploy/`, `backups/` and `replaced/`. Delete them when you are sure.

## Going back by hand

```bash
cd /Users/services/beanbrain/current
sudo deploy/rollback.sh                    # what is installed
sudo deploy/rollback.sh RELEASE [BACKUP]
```

An older release cannot open a newer schema. The number of the last migration is in the name of each backup: `beanbrain-<version>-m<number>-<time>.db`.

## Backups

Once a day and before every update and migration, to `data/backups/`. The 30 newest are kept, and the first one of every month.

To restore one, on the server:

```bash
sudo launchctl bootout system/com.beanbrain.server
cd /Users/services/beanbrain/current/backend
sudo -u services env BEANBRAIN_DATA_DIR=/Users/services/beanbrain/data .venv/bin/python -m app.restore FILE
sudo launchctl bootstrap system /Library/LaunchDaemons/com.beanbrain.server.plist
```

The data being replaced is backed up first.
