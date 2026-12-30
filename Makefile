.PHONY: setup dev check test build release deploy

setup: ## Install dependencies
	cd backend && uv sync
	cd frontend && npm ci

dev: ## Run the API on :42001 and the UI on :42002
	scripts/dev.sh

check: ## Lint the backend and type-check the frontend
	cd backend && uv run ruff check .
	cd frontend && npm run check

test:
	cd backend && uv run pytest
	cd frontend && npm test

build: ## Build the UI, which the backend then serves
	cd frontend && npm run build

release: ## Pack the committed code and the built UI into release/
	deploy/release.sh

deploy: ## Install the current commit on a server: make deploy HOST=name
	deploy/deploy.sh "$(HOST)"
