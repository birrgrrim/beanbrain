# CLAUDE.md — BeanBrain

## Project Overview
BeanBrain is a personal coffee tracking tool for managing coffee beans, grinder settings, and reviews. Built for local use.

## Stack
- **Backend**: Python 3.12+ / FastAPI / SQLAlchemy / SQLite
- **Frontend**: SvelteKit (adapter-static, single-page app) / Tailwind CSS v4 / TypeScript
- **Package manager**: uv (Python), npm (Node)
- **Deploy**: one launchd daemon behind Caddy, `services` user, see `docs/DEPLOY.md`
- **No Docker** — runs locally with `make dev`

## Running
```bash
make setup            # uv sync + npm ci
make dev              # starts both (backend :42001, frontend :42002)
make check test       # lint, type check, pytest
make build            # the backend serves the result
```

Open :42002 while developing. Production is one process on :8001 that serves the API under `/api`, uploads under `/avatars` and the UI everywhere else (`app/spa.py`).

Everything that must survive an update is in the data directory: `data/`, or `BEANBRAIN_DATA_DIR` (`app/config.py`).

## Project Structure
```
backend/
  app/
    main.py           # FastAPI app with lifespan, API under /api, UI
    config.py         # Data and frontend directories
    models.py         # SQLAlchemy models (Coffee, Review, Equipment, etc.)
    schemas.py        # Pydantic request/response schemas
    migrate.py        # Applies migrations at startup
    backup.py         # Daily and pre-migration backups
    restore.py        # Replaces the database with a backup
    spa.py            # Serves the built frontend
    database.py       # SQLite engine + session 
    seed.py           # Initial data (descriptors, origins)
    routers/          # API endpoints (coffees, reviews, equipment, scrape, etc.)
    scrapers/         # Roastery scrapers (MadHeads implemented)
  tests/              # pytest with in-memory SQLite
frontend/
  src/
    app.css           # Tailwind + custom theme (parchment colors)
    lib/
      api.ts          # Typed API client (relative /api)
      i18n.ts         # EN/UA translations (~130 keys)
      lang.ts         # Language store (localStorage, SSR-safe)
      personStore.ts  # Active person store (localStorage, SSR-safe)
      refData.ts      # Cached reference data (origins, descriptors, etc.)
      utils.ts        # Shared utilities (toggleId)
      components/     # Svelte components (21 components)
    routes/
      +page.svelte    # Main SPA (responsive sidebar + panel, tab switching)
      +layout.svelte  # Root layout (fonts, favicon, base styles)
  static/img/         # Hand-drawn illustrations (transparent PNGs)
```

## Key Design Decisions
- **Per-brew-method reviews** — one review per person per coffee per brew setup, upsert via PUT
- **Coffee stock tracking** — `in_stock` (at home) + `in_store` (at roastery), independent booleans
- **Context switcher** — person, grinder, brew method selected via header buttons (localStorage), no backend `is_default`
- **Equipment naming** — `manufacturer` + `model` for both grinders and brew setups
- **Avatars** — preset icons + custom upload (Pillow resize to 128x128), stored as path string
- **MadHeads scraper** — parses SvelteKit embedded data from HTML, supports EN/UK, all 18 products validated, retry with exponential backoff on transient errors
- **Bean rating** — hand-drawn coffee bean images (full/half/empty) replace star SVGs
- **GrindValue display** — integer part normal size, decimal part smaller (`.5` in 60% size)
- **SSR-safe localStorage** — guarded with `typeof window !== 'undefined'` (Node 22+ has broken localStorage global)

## Design Language
- **Color**: Warm parchment palette (`#f4ecdd` bg, `#faf6ee` cards, amber accents)
- **Typography**: DM Serif Display (headings) + DM Sans (body)
- **Art**: Hand-drawn coffee illustrations, transparent PNGs, consistent sepia/brown style
- **Logo**: Bean-brain icon (coffee bean + circuit board), with text variant
- **Layout**: Responsive — sidebar + content panel, tab navigation (Coffee/Roast), context switcher in header
  - xl (1280px+): 2-column with tab labels, logo with text, context switcher with names
  - md-xl: sidebar + detail, icon-only tabs, context switcher avatar-only
  - mobile (<768px): single panel mode (sidebar OR detail)

## API Patterns
All paths are under `/api`, documentation at `/api/docs`.
- Coffees: `GET/POST /coffees/`, `GET/PUT/DELETE /coffees/{id}`, `POST /coffees/{id}/refresh`
- Reviews: `PUT /coffees/{id}/reviews/` (upsert), `DELETE /coffees/{id}/reviews/{rid}`
- Grinder settings: `POST/DELETE /coffees/{id}/settings/`
- Equipment CRUD: `GET/POST/PUT/DELETE /grinders`, `/brew-setups`
- Roasteries: `GET/POST/PUT/DELETE /roasteries/`, `POST /roasteries/{id}/refresh`
- Scrape: `GET /scrape/?url=...`
- Coffee list returns `avg_rating`, `person_rating`, `default_grind` computed fields

## Database Migrations
- **Tool**: Alembic with `render_as_batch=True` (required for SQLite)
- **Auto-upgrade**: `app/migrate.py` runs migrations on backend startup, after backing up existing data
- **Backups**: `app/backup.py` copies the database once a day and before migrations, with SQLite's backup API (never `cp` a live database). It keeps the 30 newest and the first of every month, whatever their age. They go to `backups/` in the data directory
- **Config**: `backend/alembic.ini` + `backend/migrations/env.py`, uses the database in the data directory
- **Workflow**:
  ```bash
  cd backend
  # After changing models.py:
  uv run alembic revision --autogenerate -m "description of change"
  # Review generated migration in migrations/versions/, then:
  uv run alembic upgrade head
  # Check current state:
  uv run alembic current
  ```
- **Tests**: use `TESTING=1` env var (skips migrations + seed in lifespan), create tables via `Base.metadata.create_all` directly
- **Baseline**: first migration (`3817fe24fdf7`) creates the original schema, or leaves it alone if the tables exist
- **Drift**: `test_migrations.py` fails if the models and the migrated schema differ

## Testing
- Backend: pytest with in-memory SQLite (103 tests), ruff linting
- Frontend: svelte-check type validation + production build verification
- Run: `cd backend && uv run pytest tests/ -v`
- Lint: `cd backend && uv run ruff check .`
- CI: GitHub Actions runs on every push to `main` and on PRs

## Git Workflow
- **`main` branch**: direct pushes only for critical/short fixes (typos, broken prod, etc.)
- **All other work**: create an issue → branch → PR → merge after CI passes
- **Branches**: use descriptive prefixes (`ci/`, `feat/`, `fix/`, `design/`, etc.)
- **Milestones**: group related issues into milestones for releases
- **Releases**: semantic versioning, CHANGELOG.md updated with each release
- **Version**: update `frontend/package.json`, `backend/pyproject.toml`, and `backend/app/__init__.py` on release
- **PR merge**: the user decides on every merge — never auto-merge. One topic per PR, one open at a time
- **Deploy**: by the user, from `main` after the merge (`make deploy HOST=...` asks for a sudo password)
- **Private details**: this repository is public. No databases, network addresses or other details of the owner's server

### Versioning strategy
- **Schema-changing issues** (new/altered DB columns, migrations): each gets its own minor version bump (0.3.0 → 0.3.1 → 0.3.2)
- **Non-schema issues** (design, bug fixes, infra): group many into one milestone with a minor bump
- **Backup filenames**: include both release version and migration number (`beanbrain-0.3.1-m003-20260321T010000000000Z.db`, time in UTC) so schema state is always visible
- **Version bump** happens once per milestone — after the last schema-changing issue merges

### Branching strategy
- **Single-issue milestone**: feature branch → PR to `main`
- **Multi-issue milestone**: create `milestone/vX.Y.Z` branch from `main`, each issue gets a feature branch → PR to milestone branch, final PR from milestone branch → `main`
- Version bump, changelog, and release happen on the milestone branch (or `main` for single-issue) after all issues land
- Cleanup: delete feature branches and milestone branch after release

## Conventions
- Commits co-authored with Claude
- Ukrainian translations maintained alongside English
- Hand-drawn art generated externally, processed with Pillow (transparent bg removal)
- Images resized to 2x max display size and compressed with pngquant (~1.2MB total)
- `uv.lock` committed for reproducible deploys
