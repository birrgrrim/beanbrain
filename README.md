# BeanBrain

[![CI](https://github.com/birrgrrim/beanbrain/actions/workflows/ci.yml/badge.svg)](https://github.com/birrgrrim/beanbrain/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/birrgrrim/beanbrain)](https://github.com/birrgrrim/beanbrain/releases)

A personal coffee tracking tool for coffee enthusiasts. Track your beans, grinder settings, and reviews — never forget what worked.

## Features

- **Brewing** — the bags at home with their grinder settings, made to be read on a phone beside the machine. Several can be open
- **Dialling in** — record the seconds of each espresso, and BeanBrain tells what to set next to get to 25. The brews stay, so you can go on another day
- **A place to start** — for a new coffee it shows the settings of others from the same country or its neighbours
- **Cleaning the grinder** — the scale moves after it, so BeanBrain moves the older settings too, as an estimate
- **Buying** — what you have had, and whether everyone liked it, one of you or nobody. Each person rates separately
- **Adding by link** — name, flavours, origin and a sharp photo come from the roastery's page (MadHeads for now)
- **Claude** — over MCP it adds bags, saves grinds and ratings, and advises what to buy next from what the shop sells
- **Any equipment** — several grinders and ways to brew, with separate settings. The choice is hidden while there is only one
- **Ukrainian and English**, light and dark

## Tech Stack

- **Backend**: Python / FastAPI / SQLAlchemy / SQLite
- **Frontend**: SvelteKit (single-page app) / TypeScript
- **Package manager**: uv (Python), npm (Node)
- **Deploy**: launchd + Caddy reverse proxy (macOS)

## Getting Started

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (Python package manager)
- Node.js 22+

### Setup

```bash
git clone https://github.com/birrgrrim/beanbrain.git
cd beanbrain

make setup            # installs Python and Node dependencies
```

### Running

```bash
make dev              # API on :42001, UI on http://localhost:42002
```

To look around first, run `make demo` (or `make demo LANGUAGE=uk`). It opens BeanBrain with an invented household on http://127.0.0.1:42003 and never touches your own data.

### Testing

```bash
make check test       # lint, type check, tests
```

### Production Deploy

```bash
make deploy HOST=name # installs the current commit on a server over SSH
```

See [deployment](docs/DEPLOY.md).

### Claude

BeanBrain is an MCP server at `/mcp`. The settings page shows the command that connects Claude Code:

```bash
claude mcp add --scope user --transport http beanbrain http://YOUR-ADDRESS/mcp
```

Then say what happened: "we finished the Geisha, 9 from me, 8 from Kate, too sour. Opened the Coloreteada at 16.5". Or ask what to buy next. It cannot delete coffee or ratings.

Like the site, this has no login. Keep both inside your home network.

### Backups

The backend copies its database once a day and before every migration to `data/backups/`. It keeps the 30 newest copies and the first one of every month. It can also encrypt the newest one and copy it to another place, see [docs/DEPLOY.md](docs/DEPLOY.md#backups).

To restore one, stop the backend and run `uv run python -m app.restore FILE` in `backend/`.

## API Documentation

Once the backend is running:
- Swagger UI: http://localhost:42001/api/docs

## Project Structure

```
beanbrain/
├── backend/
│   ├── app/
│   │   ├── main.py        # FastAPI app, serves the API and the UI
│   │   ├── models.py      # SQLAlchemy models
│   │   ├── schemas.py     # Pydantic schemas
│   │   ├── catalog.py     # Coffees from what a roastery's site says
│   │   ├── images.py      # Local copies of photos
│   │   ├── mcp_server.py  # Tools for Claude
│   │   ├── database.py    # SQLite engine & session
│   │   ├── seed.py        # Seed data (80+ descriptors, 36 origins)
│   │   ├── routers/       # API endpoints
│   │   └── scrapers/      # Roastery scrapers (MadHeads)
│   ├── tests/             # pytest with in-memory SQLite
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── lib/
│   │   │   ├── api.ts         # Typed API client
│   │   │   ├── store.svelte.ts # Everything on the screen, changes with undo
│   │   │   ├── i18n.svelte.ts # EN/UA translations
│   │   │   ├── grind.ts       # Brews, the next setting, suggestion
│   │   │   ├── flavours.ts    # Order of flavours
│   │   │   └── components/
│   │   └── routes/            # SvelteKit pages
│   └── static/                # Icons
├── CLAUDE.md                  # AI assistant context
├── Makefile                   # dev, check, test, build, deploy
└── README.md
```

## License

MIT
