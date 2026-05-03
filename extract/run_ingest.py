"""Run scrape + MongoDB snapshot once. No HTTP server.

From repository root (after ``pip install -r extract/requirements.txt``)::

    python -m extract.run_ingest

Requires ``MONGODB_URI`` / ``MONGODB_DB_NAME`` in the environment or ``.env`` at repo root.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

from court_check.adapters.outbound.mongo.repository import MongoCauseListRepository
from court_check.adapters.outbound.mongo.uri import normalize_mongodb_uri
from court_check.application.extract_all_courts import ExtractAllCourtsUseCase
from court_check.application.ingest_all_courts_to_db import IngestAllCourtsToDbUseCase
from lahore_source.extractor import LahoreCauseListExtractor
from sindh_source.extractor import SindhCauseListExtractor

_DEFAULT_CAUSE_LIST_URL = (
    "https://data.lhc.gov.pk/dynamic/cause_list_regular_result.php?"
    "weekDay=&courtName=All%20Courts&color=All&location=All&bench=&caseNumber="
    "&lawyerCode=&lawyerName=&partyName=&lawyer_cnic=&lawyer_mobile=&t=1777736023959"
)

_DEFAULT_SINDH_API_URL = (
    "https://sstsindh.gov.pk/admin/api/causelist.php?"
    "action=getCauseList&start=0&noOfRecords=20&keyword="
)

_MONGO_CLIENT_KWARGS: dict[str, int] = {
    "serverSelectionTimeoutMS": 10_000,
    "connectTimeoutMS": 10_000,
}


def test_mongodb_connectivity(uri: str) -> None:
    """Verify URI resolves (for ``mongodb+srv``) and a server responds to ``ping``.

    Raises ``ConfigurationError`` when SRV/TXT DNS lookup fails, or
    ``PyMongoError`` when no server is selectable in time.
    """
    client = MongoClient(uri, **_MONGO_CLIENT_KWARGS)
    try:
        client.admin.command("ping")
    finally:
        client.close()


def main() -> None:
    cause_list_url = os.environ.get("CAUSE_LIST_URL", _DEFAULT_CAUSE_LIST_URL)
    sindh_api_url = os.environ.get("SINDH_CAUSE_LIST_API_URL", _DEFAULT_SINDH_API_URL)
    mongo_uri = normalize_mongodb_uri(
        os.environ.get("MONGODB_URI", "mongodb://localhost:27017")
    )
    mongo_db_name = os.environ.get("MONGODB_DB_NAME", "courtCheck")

    test_mongodb_connectivity(mongo_uri)
    print("MongoDB: connectivity OK (ping).")

    mongo_client = MongoClient(mongo_uri, **_MONGO_CLIENT_KWARGS)
    try:
        snapshot_repo = MongoCauseListRepository.from_client(mongo_client, mongo_db_name)
        extract_all = ExtractAllCourtsUseCase(
            LahoreCauseListExtractor(cause_list_url),
            SindhCauseListExtractor(sindh_api_url),
        )
        uc = IngestAllCourtsToDbUseCase(extract_all, snapshot_repo)
        bundle = uc.execute()
        print(
            "Ingest OK: "
            f"lahore_high_court={len(bundle.lahore_high_court)} rows, "
            f"sindh_high_court={len(bundle.sindh_high_court)} rows "
            "(saved to MongoDB)."
        )
    finally:
        mongo_client.close()


if __name__ == "__main__":
    main()
