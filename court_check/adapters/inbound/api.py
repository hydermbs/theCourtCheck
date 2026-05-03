from contextlib import asynccontextmanager

from fastapi import FastAPI
from pymongo import MongoClient

from court_check.adapters.inbound.routers.extract import router as extract_router
from court_check.adapters.inbound.routers.health import router as health_router
from court_check.adapters.inbound.routers.ingest import router as ingest_router
from court_check.application.get_stored_cause_list import GetStoredCauseListUseCase
from court_check.application.ingest_all_courts_to_db import IngestAllCourtsToDbUseCase


@asynccontextmanager
async def _lifespan(app: FastAPI):
    yield
    client: MongoClient | None = getattr(app.state, "mongo_client", None)
    if client is not None:
        client.close()


def create_app(
    *,
    mongo_client: MongoClient,
    mongo_db_name: str,
    get_stored_cause_list_use_case: GetStoredCauseListUseCase,
    ingest_all_courts_to_db_use_case: IngestAllCourtsToDbUseCase | None = None,
) -> FastAPI:
    app = FastAPI(
        title="TheCourtCheck",
        description=(
            "Cause-list API: GET/POST /extract returns the latest snapshot from MongoDB. "
            "Snapshots are written by the separate extract job (see extract/run_ingest.py)."
            + (
                " POST /ingest is also available on this instance."
                if ingest_all_courts_to_db_use_case is not None
                else ""
            )
        ),
        version="0.1.0",
        lifespan=_lifespan,
    )
    app.state.mongo_client = mongo_client
    app.state.mongo_db_name = mongo_db_name
    app.state.get_stored_cause_list_use_case = get_stored_cause_list_use_case
    app.state.ingest_all_courts_to_db_use_case = ingest_all_courts_to_db_use_case
    app.include_router(health_router)
    app.include_router(extract_router, prefix="/api/v1/cause-list")
    if ingest_all_courts_to_db_use_case is not None:
        app.include_router(ingest_router, prefix="/api/v1/cause-list")
    # Convenience aliases — hidden from OpenAPI to avoid duplicates
    app.include_router(extract_router, prefix="", include_in_schema=False)
    if ingest_all_courts_to_db_use_case is not None:
        app.include_router(ingest_router, prefix="", include_in_schema=False)
    return app
