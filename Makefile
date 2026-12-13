dev:
	uv run --no-project dev.py
test:
	cd apps/api && uv run pytest
	cd apps/web && npm test
lint:
	cd apps/api && uv run ruff check . && uv run mypy .
	cd apps/web && npm run lint
build:
	cd apps/api && uv run python export.py
	cd apps/web && npm run types && npm run build
dataset-index:
	cd apps/api && uv run python dataset.py index
dataset-discover:
	cd apps/api && uv run python dataset.py discover
