# BeanBrain

[![CI](https://github.com/birrgrrim/beanbrain/actions/workflows/ci.yml/badge.svg)](https://github.com/birrgrrim/beanbrain/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/birrgrrim/beanbrain)](https://github.com/birrgrrim/beanbrain/releases)

A personal coffee tracking tool for coffee enthusiasts. Track your beans, grinder settings, and reviews — never forget what worked.

## Features

- **Coffee catalog** — store beans with roastery, origin, process, roast level, score, taste profile, prices
- **Auto-fill from URL** — paste a MadHeads roastery link to auto-import all details, image, descriptors, and prices
- **Refresh & batch refresh** — re-scrape individual coffees or all coffees from a roastery (polite 3s delays)
- **Grinder settings** — remember the right setting per coffee/grinder/brew setup combination
- **Reviews** — one review per person per coffee, rate with coffee bean icons, add taste descriptors
- **Roastery vs personal taste** — see what the roastery claims vs what you actually taste
- **Stock tracking** — independent "at home" and "in store" status, stock-priority sorting
- **Sidebar filters** — filter by origin, roastery, roast level, rating, descriptors, stock status
- **Sidebar sorting** — sort by date, rating, price, or name (with stock priority always applied)
- **Equipment management** — grinders (auto/manual), brew setups (espresso, pourover, etc.), defaults
- **Bilingual** — full EN/UA interface with one-click language toggle
- **Responsive** — desktop (sidebar + 2-column detail), tablet (compact), mobile (single-panel navigation)
- **Hand-drawn design** — custom coffee illustrations, bean-brain logo, warm parchment theme

## Tech Stack

- **Backend**: Python / FastAPI / SQLAlchemy / SQLite
- **Frontend**: SvelteKit (single-page app) / Tailwind CSS v4 / TypeScript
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

### Testing

```bash
make check test       # lint, type check, backend tests
```

### Production Deploy

```bash
make deploy HOST=name # installs the current commit on a server over SSH
```

See [deployment](docs/DEPLOY.md).

### Backups

The backend copies its database once a day and before every migration to `data/backups/`. It keeps the 30 newest copies and the first one of every month.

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
│   │   │   ├── i18n.ts        # EN/UA translations (~130 keys)
│   │   │   ├── refData.ts     # Cached reference data store
│   │   │   └── components/    # 21 Svelte components
│   │   └── routes/            # SvelteKit pages
│   └── static/img/            # Hand-drawn illustrations
├── CLAUDE.md                  # AI assistant context
├── Makefile                   # dev, check, test, build, deploy
└── README.md
```

## License

MIT
