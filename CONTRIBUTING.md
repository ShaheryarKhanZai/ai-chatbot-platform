# Contributing

## Setup

See the Quick Start in [README.md](README.md).

## Before opening a PR

```bash
cd backend
pytest tests/ -v
ruff check app

cd frontend
npx tsc --noEmit
npm run build
```

## Conventions

- Backend: type hints everywhere, docstrings explain *why* not *what*, no
  bare `except:` — catch specific exceptions or `Exception` with a comment
  on why it's intentionally broad.
- Frontend: components stay presentational; data fetching lives in
  `lib/api.ts`, not scattered across components.
- Every new backend module that has non-trivial logic (parsing, scoring,
  fusion math) gets a unit test that doesn't require a database.

## Commit style

Conventional commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`) are
appreciated but not enforced.
