# CLAUDE.md — BeanBrain

## Project Overview
BeanBrain is a personal coffee tracking tool for managing coffee beans, grinder settings, and reviews. Built for local use.

## Stack
- **Backend**: Python 3.12+ / FastAPI / SQLAlchemy / SQLite
- **Frontend**: SvelteKit 3 (adapter-static, single-page app) / TypeScript, plain CSS
- **Package manager**: uv (Python), npm (Node)
- **Deploy**: one launchd daemon behind Caddy, `services` user, see `docs/DEPLOY.md`
- **No Docker** — runs locally with `make dev`

## Running
```bash
make setup            # uv sync + npm ci
make dev              # starts both (backend :42001, frontend :42002)
make check test       # lint, type check, pytest
make build            # the backend serves the result
make demo             # invented coffee on :42003, LANGUAGE=uk for Ukrainian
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
    catalog.py        # Coffees, origins and flavours from a scraped page
    mcp_server.py     # MCP endpoint at /mcp, calls the router functions
    images.py         # Local copies of photos, only from known hosts
    backup_key.py     # Creates the key for encrypted copies
    restore.py        # Replaces the database with a backup
    spa.py            # Serves the built frontend
    database.py       # SQLite engine + session 
    demo.py           # Invented household for `make demo` and screenshots
    seed.py           # Initial data (descriptors, origins)
    routers/          # API endpoints (coffees, reviews, equipment, scrape, etc.)
    scrapers/         # Roastery scrapers (MadHeads implemented)
  tests/              # pytest with in-memory SQLite
frontend/
  src/
    app.css           # Colours, type and shared controls
    lib/
      api.ts          # Typed API client (relative /api)
      store.svelte.ts # All data on the screen, `change()` with undo, active grinder and setup
      i18n.svelte.ts  # EN/UA texts, names of flavours and origins
      grind.ts        # Brews, the next setting, suggestion for new coffee (tested)
      verdict.ts      # Whether to buy again (tested)
      flavours.ts     # Order of flavours
      components/
    routes/
      +page.svelte    # Brewing: bags at home
      all/            # Buying: all coffee they have had
      coffees/[id]/   # One coffee: Brew, taste/, edit/
      new/            # Add by link or by hand
      settings/       # People, grinders, brew setups, access for Claude, backups
  static/             # Icons, manifest for the home screen
```

## Key Design Decisions
- **Two modes** — Brewing (`/`): what is at home, with its grind. Buying (`/all`): what they have had and whether each person liked it, adding a bag. The page of a coffee has two as well: Brew and Taste
- **Phone beside the machine** — the grind, brews and ratings are entered on the phone. Choosing and adding coffee is mostly done with Claude over MCP
- **Several open bags** — `opened_at` is set while a bag is open. `in_stock` means at home
- **Brews** — each `grinder_settings` row is one brew, with seconds from the first drop, grams and a note, and is never updated. A row without seconds is a setting that was only saved
- **The next setting** — `ownGrind` in `grind.ts`: an espresso should take 25 ± 2 s, a larger number is coarser. Other methods have no goal. A coffee without brews gets a setting from similar ones
- **Cleaning the grinder** — a `grinder_cleanings` row with a date and the shift of the scale. Old brews never change: `ownGrind` adds the shifts of later cleanings and shows the result with ≈. Without a typed shift, `shiftAt` takes it from coffees brewed before and after. Brews without a date are older than any cleaning
- **Separate ratings** — one review per person per coffee per brew setup, upsert via PUT. A field that is not sent keeps its value A coffee may be bad as an espresso and good in a drip bag, so Buying shows a verdict for each way (`judged`)
- **Drip bags** — the `dripbag` method has no grind (`needsGrind`)
- **Equipment stays out of the way** — a choice of grinder or brew setup appears only if there are several (localStorage)
- **Flavours** — matched by the Ukrainian name first, then the English one. Unknown ones are created
- **Photos** — cropped to the bag and resized from the original on first use, in `images/` of the data directory
- **MadHeads scraper** — turns the SvelteKit data in the page into JSON (`page_data`), retry with exponential backoff. The first page of the site has the whole catalogue. The slug in a link picks the variant: weight, grind and roast
- **Same coffee** — `catalog.find_coffee`: the same link, or the same photo and roast. Another roast is another coffee
- **MCP** — it records what the owner tells. Advice on what to buy stays in the chat, the site does not show it. No tool deletes coffee or ratings. No login, like the site: home network only

## Design Language
- **Colour**: white or near-black page, espresso ground `#3b2319` for bags. Grind numbers on it are caramel `#e9b872` for every coffee. Open bags are dark cards, closed ones light. The owner does not like red and pink as main colours
- **Typography**: Sofia Sans Condensed 800 for headings and numbers, Sofia Sans for text, both bundled
- **Logo**: a flat bean with brain folds, dark brown, cream in the dark theme
- **Each number has its own look**: a rating is given in ten beans (`Beans`), lists show it as a number. The grind has the turning scale of a grinder (`Collar`), seconds the ring of a stopwatch (`Timer`), what the roastery says about taste has bars. Motion is short and off with `prefers-reduced-motion`
- **Controls**: outlined pills at least 44 px high, one filled button for the main action
- **Screens**: the mode switch is at the top everywhere. Cards fill 1, 2 or 3 columns. The page of a coffee has the photo, the work and the facts side by side from 1100 px, each on its own ground to the edge of the window. The grind is visible without scrolling. Check at 360, 390, 820 and 1440 px

## API Patterns
All paths are under `/api`, documentation at `/api/docs`.
- Coffees: `GET/POST /coffees/`, `GET/PUT/DELETE /coffees/{id}`, `POST /coffees/{id}/refresh`
- Reviews: `PUT /coffees/{id}/reviews/` (upsert), `DELETE /coffees/{id}/reviews/{rid}`
- Grinder settings: `POST/DELETE /coffees/{id}/settings/`
- Cleanings: `POST/DELETE /grinders/{id}/cleanings`
- Equipment CRUD: `GET/POST/PUT/DELETE /grinders`, `/brew-setups`
- Roasteries: `GET/POST/PUT/DELETE /roasteries/`, `POST /roasteries/{id}/refresh`
- Scrape: `GET /scrape/?url=...`
- Bags: `POST /coffees/from-url`, `POST /coffees/{id}/open`, `POST /coffees/{id}/finish`, `GET /coffees/{id}/image`

## Database Migrations
- **Tool**: Alembic with `render_as_batch=True` (required for SQLite)
- **Auto-upgrade**: `app/migrate.py` runs migrations on backend startup, after backing up existing data
- **Backups**: `app/backup.py` copies the database once a day and before migrations, with SQLite's backup API (never `cp` a live database). It keeps the 30 newest and the first of every month, whatever their age. They go to `backups/` in the data directory. If `backup-key.pub` is there, the newest is encrypted into `BEANBRAIN_OFFSITE_DIR`, and `deploy/offsite-copy.sh` carries it to iCloud Drive as another user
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
- Backend: pytest with in-memory SQLite (132 tests), ruff linting
- Frontend: vitest, svelte-check type validation + production build verification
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
- **Private details**: this repository is public. No databases, photos of the owner's data (use `make demo` and `scripts/screenshots.py`), network addresses or other details of the owner's server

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
- `uv.lock` committed for reproducible deploys
