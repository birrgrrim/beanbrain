# Deployment

BeanBrain runs on a Mac as one launchd daemon under a service user without a login, behind Caddy. The scripts are in `deploy/`.

```
/Users/services/beanbrain/
├── current -> releases/<name>
├── releases/       # code, built UI and a Python environment for each release
├── data/           # database, backups and uploaded avatars
├── offsite/        # encrypted backups, waiting to be copied away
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

The server listens on `127.0.0.1:8001`. Caddy puts it on the network.

## Address

`deploy/install-site.sh` expects one Caddy shared by all sites of the server: the daemon `com.services.caddy` with `/Users/services/caddy/Caddyfile`, which has `local_certs`, `storage file_system /Users/services/caddy/data` and `import sites/*.caddy`, and the certificate of its authority in `/Users/services/caddy/root.crt`.

```bash
sudo /Users/services/beanbrain/current/deploy/install-site.sh beanbrain.example [OTHER_ADDRESS...]
```

The domain works over HTTPS, and plain HTTP leads there. Other addresses, such as an IP, stay on plain HTTP. If the site does not answer, the previous one comes back. Restarting Caddy interrupts the other sites for a moment.

Every device has to trust `root.crt` once. On iOS, install the profile, then turn it on in Settings → General → About → Certificate Trust Settings. If the address changed, connect Claude again with the command from the settings page.

On an iPhone, open the site in Safari and choose Share → Add to Home Screen.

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

### Copies on another machine

Backups on the same disk do not survive the disk. With a key, the newest one is also encrypted with [age](https://age-encryption.org) and copied to a synced folder. The settings page shows the age of both, and every page warns when either is older than 48 hours. Photos of coffee and uploaded avatars are not included.

1. Create a key, and save the secret half in a password manager. It is shown once, and without it the copies are useless.

   ```bash
   cd /Users/services/beanbrain/current/backend
   sudo -u services env BEANBRAIN_DATA_DIR=/Users/services/beanbrain/data .venv/bin/python -m app.backup_key
   ```

   To use a key that another application already has, put its public half into `data/backup-key.pub` instead.

2. As the user who owns the synced folder, without sudo. The default is iCloud Drive.

   ```bash
   /Users/services/beanbrain/current/deploy/install-offsite.sh [FOLDER]
   ```

   macOS may ask to let `bash` use iCloud Drive. This works only while that user is logged in on the screen of the server; locking the screen is fine.

The server encrypts, and the job copies, every 30 minutes, so the first copy may take an hour.

### Restoring

On the server:

```bash
sudo launchctl bootout system/com.beanbrain.server
cd /Users/services/beanbrain/current/backend
sudo -u services env BEANBRAIN_DATA_DIR=/Users/services/beanbrain/data .venv/bin/python -m app.restore FILE
sudo launchctl bootstrap system /Library/LaunchDaemons/com.beanbrain.server.plist
```

For an `.age` file it asks for the secret key. The data being replaced is backed up first.
