# TheCourtCheck

Cause-list data for Pakistani high courts: **scraped and snapshotted offline**, then **served over HTTP** from MongoDB. The API does not scrape on read in the default deployment.

---

## How data is collected

Collection happens in the **ingest** path only. There is no live scraping when clients call the extract endpoints in production wiring.

### Flow

1. **`ExtractAllCourtsUseCase`** runs two extractors and builds one `CourtsExtractBundle` (`lahore_high_court` + `sindh_high_court`).
2. **`IngestAllCourtsToDbUseCase`** runs that use case, then **`MongoCauseListRepository.save_bundle`** inserts **one document** into MongoDB collection `cause_list_snapshots` with a UTC `created_at` timestamp.

### Lahore High Court (HTML)

- **Adapter:** `lahore_source/extractor.py` → `LahoreCauseListExtractor`.
- **Mechanism:** HTTP GET to a configurable cause-list URL (default: LHC `cause_list_regular_result.php` query on `data.lhc.gov.pk`), HTML parsed with BeautifulSoup in `scraping/lahore_high_court/extract_cases.py` (`LahoreHighCourt` class). Tables and bench headers are interpreted into structured rows.
- **Output rows:** `CaseRow` (`justice`, `sequence_number`, `category`, `case_number`, `case_title`, petitioner/respondent fields, lawyer, `status`, etc.) — see `court_check/domain/models.py`.

### Sindh Service Tribunal (API + PDFs)

- **Adapter:** `sindh_source/extractor.py` → `SindhCauseListExtractor`.
- **Mechanism:** HTTP GET to a JSON causelist API (default: `sstsindh.gov.pk` `causelist.php`). The client reads the index, discovers PDF names, downloads each PDF, and parses case lines with PyMuPDF (`fitz`) in `scraping/sindh_high_court/extract_cases.py` (`SindhHighCourt` class).
- **Output rows:** `SindhCaseRow` (`cause_list_date`, `status`, parties, `advocates`, `source_pdf`, etc.).

### Shared HTTP layer

- **`scraping/adapter/request.py`:** thin `requests`-based GET wrapper used by both scrapers.

### How to run ingest today

| Method | Command / action |
|--------|------------------|
| **CLI (recommended)** | From repo root, with `extract/requirements.txt` installed: `python -m extract.run_ingest`. Loads `.env`, pings MongoDB, runs both courts, writes one snapshot. |
| **HTTP** | `POST /api/v1/cause-list/ingest` (and alias `POST /ingest`) **exist in the codebase** but are **not registered** in the default app in `api/main.py` (`ingest_all_courts_to_db_use_case=None`). To expose them you must wire `IngestAllCourtsToDbUseCase` at the composition root and install scrape dependencies on that process. |

Environment variables used by ingest (see `extract/run_ingest.py`):

| Variable | Role |
|----------|------|
| `MONGODB_URI` | MongoDB connection string (default `mongodb://localhost:27017`). |
| `MONGODB_DB_NAME` | Database name (default `courtCheck`). |
| `CAUSE_LIST_URL` | Optional override for Lahore HTML URL. |
| `SINDH_CAUSE_LIST_API_URL` | Optional override for Sindh JSON API URL. |

---

## How the API provides data

- **`GetStoredCauseListUseCase`** calls **`MongoCauseListRepository.get_latest_bundle`**: `find_one` on `cause_list_snapshots` sorted by **`created_at` descending**, then maps the document (minus `_id` / `created_at`) to `CourtsExtractBundle`.
- Responses are wrapped as **`CourtsExtractResponse`** with a single field **`data`** containing that bundle (Pydantic / OpenAPI schema).
- If **no snapshot** exists, extract routes return **HTTP 404** with a message telling the client to run ingest first.
- **`GET /health`** runs `admin.command("ping")` on the same Mongo client. On failure the handler still returns JSON but sets **HTTP 503** and `mongodb.connected: false`.

The API process (`api/requirements.txt`) is intentionally **light**: FastAPI, uvicorn, pymongo, pydantic, dotenv — **not** the PDF/HTML scrape stack, which matches **ingest disabled** in `api/main.py`.

---

## Endpoints

Routers are mounted in `court_check/adapters/inbound/api.py`. Unless noted, paths are also available under the **empty prefix** as **hidden** duplicates (same handlers, `include_in_schema=False`).

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/health` | Liveness / Mongo connectivity (`ping`). |
| `GET` | `/api/v1/cause-list/extract` | Latest snapshot from MongoDB. |
| `POST` | `/api/v1/cause-list/extract` | Same as GET (no body semantics; read-only DB read). |
| `GET` | `/extract` | Alias of above. |
| `POST` | `/extract` | Alias of above. |
| `POST` | `/api/v1/cause-list/ingest` | Run scrapers + insert snapshot — **only if** `ingest_all_courts_to_db_use_case` is wired in `create_app`. |
| `POST` | `/ingest` | Alias of above (same condition). |

**Default `api/main.py`:** extract + health only; **ingest routes are omitted.**

Run the API (from repo root, with `api/requirements.txt`):

```bash
uvicorn main:app --reload
```

(`main.py` at repo root imports `app` from `api/main.py`.)

OpenAPI docs: `/docs` (FastAPI).

---

## Scalability

**What scales well today**

- **Read path:** Stateless FastAPI workers can scale **horizontally** behind a load balancer. Each instance opens a Mongo client; reads are a single indexed query for the latest document.
- **MongoDB:** One document per successful ingest keeps reads simple. A **descending index on `created_at`** is created lazily on first read/write (`repository.py`), which supports the “latest snapshot” query efficiently as history grows.
- **Write path (ingest):** Decoupled from the API in the recommended setup: run **`python -m extract.run_ingest`** on a schedule (cron, Kubernetes CronJob, queue worker). Heavy work (PDF download/parse, HTML parse) does not run inside every API replica.

**Natural limits and follow-ups**

- Each snapshot stores **full** Lahore + Sindh row lists in one document — large payloads and memory use on ingest/read; **pagination**, **per-court endpoints**, or **sharded snapshots** would be design evolutions (see `task.md` follow-ups).
- The stack uses **sync** pymongo and sync route handlers; high concurrency may eventually favor **Motor** + async routes or a connection pool tuned for your Atlas tier.
- Source sites impose **rate limits and availability**; scaling ingest often means **spacing jobs**, retries, and backoff rather than only adding CPU.

---

## Repository layout (quick reference)

| Area | Path |
|------|------|
| Domain models | `court_check/domain/models.py` |
| Ports | `court_check/domain/ports.py` |
| Mongo adapter | `court_check/adapters/outbound/mongo/` |
| HTTP app factory | `court_check/adapters/inbound/api.py` |
| Routers | `court_check/adapters/inbound/routers/` |
| Composition root (API) | `api/main.py` |
| One-shot ingest CLI | `extract/run_ingest.py` |
| Lahore / Sindh wiring | `lahore_source/`, `sindh_source/` |
| Low-level scraping | `scraping/` |

For implementation notes and decisions, see `task.md`.
