"""Composition root for the HTTP API (MongoDB reads only; no scrapers).

From repository root (after ``pip install -r api/requirements.txt``)::

    uvicorn api.main:app --reload

Set ``MONGODB_URI`` / ``MONGODB_DB_NAME`` (optional ``.env`` at repo root).
"""

import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

from court_check.adapters.inbound.api import create_app
from court_check.adapters.outbound.mongo.repository import MongoCauseListRepository
from court_check.adapters.outbound.mongo.uri import normalize_mongodb_uri
from court_check.application.get_stored_cause_list import GetStoredCauseListUseCase

_mongo_uri = normalize_mongodb_uri(
    os.environ.get("MONGODB_URI", "mongodb://localhost:27017")
)
_mongo_db_name = os.environ.get("MONGODB_DB_NAME", "courtCheck")

_mongo_client = MongoClient(_mongo_uri)
_snapshot_repo = MongoCauseListRepository.from_client(_mongo_client, _mongo_db_name)

app = create_app(
    mongo_client=_mongo_client,
    mongo_db_name=_mongo_db_name,
    get_stored_cause_list_use_case=GetStoredCauseListUseCase(_snapshot_repo),
    ingest_all_courts_to_db_use_case=None,
)

__all__ = ["app"]
