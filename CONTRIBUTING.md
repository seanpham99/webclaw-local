# Contributing

Pull requests welcome. Small, focused changes preferred.

## Dev setup

```bash
cp .env.example .env
# Edit .env with your 9Router key
```

## Run

```bash
docker compose up -d       # Webclaw scraper
python3 adapter.py         # LLM adapter (or ./start-adapter.sh)
```

## Tests

```bash
pip install pytest
pytest -v
```

## Lint

```bash
pip install ruff mypy
ruff check .
mypy adapter.py
```

## PR checklist

- [ ] `ruff check .` passes
- [ ] `mypy adapter.py` passes
- [ ] `pytest -v` passes
- [ ] `.env.example` updated if new config added
- [ ] CHANGELOG.md entry added under `## Unreleased`
