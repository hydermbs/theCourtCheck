# Task: MongoDB-backed cause list storage

## Goal

- Persist scraped cause-list data in MongoDB.
- **GET/POST `/extract`** (and `/api/v1/cause-list/extract`) return data **read from the database** (latest snapshot), not live scraping.
- Provide a separate **ingest** operation that runs scrapers and writes a new snapshot.

## Source of truth (verified in repo)

- Domain models: `court_check/domain/models.py` — `CaseRow`, `SindhCaseRow`, `CourtsExtractBundle`.
- Scrapers: `lahore_source/extractor.py`, `sindh_source/extractor.py` → `ExtractAllCourtsUseCase` runs both.
- API: `court_check/adapters/inbound/routers/extract.py` — previously called `ExtractAllCourtsUseCase.execute()` directly.

## Decisions (anti-hallucination)

| Topic | Decision |
|-------|----------|
| Driver | `pymongo` (sync), matches sync FastAPI route handlers. |
| Collection | `cause_list_snapshots` — one document per successful ingest. |
| Document shape | Pydantic `CauseListSnapshotDocument` in `court_check/adapters/outbound/mongo/snapshot_document.py`: `created_at` (UTC), `lahore_high_court` / `sindh_high_court` as nested `CaseRow` / `SindhCaseRow` lists (serialized via `model_dump()` on insert). |
| Latest read | `find_one` with `sort=[("created_at", -1)]`. |
| Index | `created_at` descending; created **lazily** on first read/write so importing `main` does not require a running MongoDB. |
| Env | `MONGODB_URI` (default `mongodb://localhost:27017`), `MONGODB_DB_NAME` (default `courtCheck`). Optional root `.env` loaded via `python-dotenv` in `main.py`. |
| Health | `GET /health` runs `admin.command("ping")`; JSON shows `mongodb.connected` and configured DB name; **503** if ping fails. |
| Secrets | Use `.env` (gitignored); copy from `.env.example` — never commit credentials. |
| Empty DB | Extract endpoints return **404** with a clear message; client must call ingest first. |
| Ingest route | `POST /api/v1/cause-list/ingest` (and duplicate at `POST /ingest` for parity with extract alias). |

## How to run the scraper (populate MongoDB)

The scrapers run only as part of **ingest** (not on `/extract`).

| Method | What to do |
|--------|------------|
| HTTP | Start app (`uvicorn main:app`), then **`POST /api/v1/cause-list/ingest`** or **`POST /ingest`** (same behavior). Optional: `curl -X POST http://127.0.0.1:8000/ingest` |
| CLI | From repo root: **`python run_ingest.py`** — loads `.env`, runs both court extractors, writes one snapshot. |

After a successful ingest, **`GET /extract`** returns that data from the database.

## Checklist

- [x] Add `pymongo` to `requirements.txt`.
- [x] Domain port `CauseListSnapshotRepositoryPort` (`save_bundle`, `get_latest_bundle`).
- [x] `MongoCauseListRepository` adapter.
- [x] `IngestAllCourtsToDbUseCase`, `GetStoredCauseListUseCase`.
- [x] Wire `main.py` + `create_app` + lifespan closes client.
- [x] Extract router reads from DB; new ingest router.
- [x] `task.md` maintained (this file).
- [x] `run_ingest.py` CLI for one-shot scrape + save.

## Follow-ups (not in scope unless requested)

- Scheduled ingest (cron/Celery).
- Pagination / court-specific queries.
- Motor + async routes.
